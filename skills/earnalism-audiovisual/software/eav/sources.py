"""Source adapters: detect a source's kind, run the `text` adapter and emit the Maison export shape `init` validates.

Pure: `build_text` reads files and returns a document plus a rights-gate verdict; only `write_src` writes (and only
`make.run` calls it). Nothing here fetches anything, infers a language or a rights basis, or names a title.

Markdown subset (everything else is refused with its line number, never dropped):
  ATX headings `#`..`###`, blank-line-separated paragraphs, `>` blockquote blocks (verse, line breaks kept),
  `*x*` `_x_` `**x**` emphasis (markers removed) and `[text](url)` links (url dropped, recorded, never opened)."""
import hashlib
import json
import os
import re
import unicodedata
import uuid
from pathlib import Path

from . import cli, languages, sourcerights
from .record import sha256_file

ADAPTER_VERSION = "1"
KINDS = ("maison_export", "text", "series")
TEXT_SUFFIXES = (".md", ".txt")
# Input caps, so a hostile or mistaken input cannot exhaust memory. Chosen well above any real text source (a long novel
# is about 3 MB of plain text) and far above every fixture, yet bounded: 4 MiB for one file, 16 MiB for a whole source.
MAX_FILE_BYTES = 4 * 1024 * 1024
MAX_TOTAL_BYTES = 16 * 1024 * 1024
NAMESPACE = uuid.UUID("5d0e6c3a-7f41-4b8e-9a2c-3e1f0b7a6d94")
SCHEMA_NOTE = "references/sources.md"


def _languages() -> tuple:
    return languages.codes()


# ------------------------------------------------------------------------------------------------ detect and hash
def guard_input(f) -> int:
    """The size of a source file after refusing a symlink (a link could be re-pointed between hash and read) and a file
    over MAX_FILE_BYTES. Raises ValueError naming the path."""
    f = Path(f)
    if f.is_symlink():
        raise ValueError(f"{f} is a symlink; a source is never read through a link (copy the real file in)")
    size = f.stat().st_size
    if size > MAX_FILE_BYTES:
        raise ValueError(f"{f} is {size} bytes, larger than the {MAX_FILE_BYTES} byte limit for one source file")
    return size


def guard_total(sizes, what) -> None:
    if sum(sizes) > MAX_TOTAL_BYTES:
        raise ValueError(f"{what} is {sum(sizes)} bytes in total, larger than the {MAX_TOTAL_BYTES} byte limit for one source")


def detect(path, *, series: bool = False) -> str:
    s = str(path)
    accepted = f"a Maison export (.json), a {' or '.join(TEXT_SUFFIXES)} file, or a folder of them (series: a .md outline)"
    if "://" in s:
        raise ValueError(f"a URL is never a source ({s}); give {accepted}")
    p = Path(s)
    if not p.exists():
        raise ValueError(f"{s} does not exist; give {accepted}")
    if p.is_symlink():
        raise ValueError(f"{s} is a symlink; a source is never read through a link (copy the real file in)")
    if p.is_dir():
        if series:
            raise ValueError(f"series needs a .md outline file, not a folder ({s})")
        return "text"
    suffix = p.suffix.lower()
    if suffix == ".json":
        if series:
            raise ValueError(f"series needs a .md outline, not {s}")
        guard_input(p)
        try:
            d = json.loads(p.read_text(encoding="utf-8"))
        except (OSError, ValueError) as e:
            raise ValueError(f"{s} is not readable JSON: {e}") from e
        if isinstance(d, dict) and "units" in d:
            return "maison_export"
        raise ValueError(f"{s} is JSON without top-level units, so it is not a Maison export; give {accepted}")
    if suffix in TEXT_SUFFIXES:
        if series:
            if suffix != ".md":
                raise ValueError(f"series needs a .md outline, got {suffix}")
            return "series"
        return "text"
    raise ValueError(f"{suffix or s} is not a source; accepted: {accepted}")


def _files(path: Path) -> tuple[list[Path], list[str]]:
    """(accepted files in natural order, ignored hidden names). A visible file we cannot read as text is refused."""
    if path.is_symlink():
        raise ValueError(f"{path} is a symlink; a source is never read through a link (copy the real file in)")
    if path.is_file():
        guard_input(path)
        return [path], []
    accepted, ignored = [], []
    for f in sorted(path.iterdir(), key=lambda q: q.name):
        if f.name.startswith("."):
            ignored.append(f.name)
        elif f.is_symlink():
            raise ValueError(f"{f.name} in {path} is a symlink; a source is never read through a link "
                             "(copy the real file in)")
        elif f.is_file() and f.suffix.lower() in TEXT_SUFFIXES:
            accepted.append(f)
        else:
            raise ValueError(f"{f.name} in {path} is not a {'/'.join(TEXT_SUFFIXES)} file; "
                             "remove it or move it out (a source is never partly read)")
    if not accepted:
        raise ValueError(f"{path} holds no {'/'.join(TEXT_SUFFIXES)} files")
    accepted.sort(key=lambda q: _natural(q.name))
    guard_total([guard_input(f) for f in accepted], str(path))
    return accepted, ignored


def _natural(name: str):
    return [int(t) if t.isdigit() else t for t in re.split(r"(\d+)", name.lower())]


def input_sha256(path) -> str:
    p = Path(path)
    if p.is_file():
        return sha256_file(p)
    files, _ = _files(p)
    pairs = sorted((f.name, sha256_file(f)) for f in files)
    return hashlib.sha256(json.dumps(pairs, ensure_ascii=False).encode("utf-8")).hexdigest()


# ------------------------------------------------------------------------------------------------ parsing
def _normalise(text: str) -> str:
    text = text.lstrip("﻿").replace("\r\n", "\n").replace("\r", "\n")
    return unicodedata.normalize("NFC", text)


_LINK = re.compile(r"\[([^\]]*)\]\(([^)\s]*)[^)]*\)")
_REFUSE = (
    (re.compile(r"^\s*(```|~~~)"), "fenced code"),
    (re.compile(r"^(\t| {4})\S"), "indented code"),
    (re.compile(r"^\s*\|.*|^.*\|.*\|.*$"), "a table"),
    (re.compile(r"!\["), "an image"),
    (re.compile(r"<[A-Za-z/!?]"), "raw HTML"),
    (re.compile(r"\[\^"), "a footnote"),
    (re.compile(r"^\s*([-*+]|\d+[.)])\s"), "a list item"),
    (re.compile(r"^\s*(-{3,}|\*{3,}|_{3,}|={2,})\s*$"), "a rule or setext underline"),
    (re.compile(r"^\s*#{4,}"), "a heading deeper than ###"),
    (re.compile(r"`"), "inline code"),
)


def _refuse(line: str, n: int) -> None:
    for rx, what in _REFUSE:
        if rx.search(line):
            raise ValueError(f"line {n}: {what} is outside the Markdown subset (headings, paragraphs, > verse, "
                             f"emphasis, links); rewrite it as plain prose")


def _inline(text: str, n: int, links: list) -> str:
    """Remove emphasis markers and links (keeping the link text). Appends dropped urls to `links`."""
    def link(m):
        if not m.group(1).strip():
            raise ValueError(f"line {n}: a link with no text")
        links.append(m.group(2))
        return m.group(1)
    text = _LINK.sub(link, text)
    text = re.sub(r"(\*\*|__)(?=\S)(.+?)(?<=\S)\1", r"\2", text)
    text = re.sub(r"(?<![\w*])\*(?=\S)([^*]+?)(?<=\S)\*(?![\w*])", r"\1", text)
    text = re.sub(r"(?<![\w_])_(?=\S)([^_]+?)(?<=\S)_(?![\w_])", r"\1", text)
    return " ".join(text.split())


def _block(kind, lines, links):
    first_n = lines[0][0]
    if kind == "verse":
        text = "\n".join(_inline(t, n, links) for n, t in lines)
    else:
        text = _inline(" ".join(t for _, t in lines), first_n, links)
    return {"kind": kind, "text": text, "line": first_n, **({"links": list(links)} if links else {})}


def parse_markdown(text: str) -> list[dict]:
    """Blocks {"kind": heading|paragraph|verse, "text", "line"}; `links` (dropped urls) only when a block had any."""
    out: list[dict] = []
    cur: list[tuple[int, str]] = []
    cur_kind = None

    def flush():
        nonlocal cur, cur_kind
        if cur:
            links: list = []
            b = _block(cur_kind, cur, links)
            if cur_kind == "paragraph" and not b["text"].strip():
                raise ValueError(f"line {cur[0][0]}: an empty block")
            if cur_kind == "paragraph" and _LINK.fullmatch(" ".join(t for _, t in cur).strip()):
                raise ValueError(f"line {cur[0][0]}: a link-only line is outside the Markdown subset")
            out.append(b)
        cur, cur_kind = [], None

    for n, raw in enumerate(_normalise(text).split("\n"), 1):
        if not raw.strip():
            flush()
            continue
        if raw.lstrip().startswith(">") and not raw.startswith(("\t", "    ")):
            body = raw.lstrip()[1:]
            body = body[1:] if body.startswith(" ") else body
            _refuse(body, n)
            if cur_kind != "verse":
                flush()
                cur_kind = "verse"
            cur.append((n, body.strip()))
            continue
        _refuse(raw, n)
        m = re.match(r"^(#{1,3})[ \t]+(.+?)[ \t]*#*[ \t]*$", raw)
        if m:
            flush()
            links: list = []
            body = _inline(m.group(2), n, links)
            if not body:
                raise ValueError(f"line {n}: an empty heading")
            out.append({"kind": "heading", "text": body, "line": n, **({"links": links} if links else {})})
            continue
        if cur_kind == "verse":
            flush()
        if cur_kind is None:
            cur_kind = "paragraph"
        cur.append((n, raw.strip()))
    flush()
    return out


def parse_plain(text: str) -> list[dict]:
    out, cur, start = [], [], 0
    for n, raw in enumerate(_normalise(text).split("\n"), 1):
        if raw.strip():
            if not cur:
                start = n
            cur.append(" ".join(raw.split()))
        elif cur:
            out.append({"kind": "paragraph", "text": " ".join(cur), "line": start})
            cur = []
    if cur:
        out.append({"kind": "paragraph", "text": " ".join(cur), "line": start})
    return out


# ------------------------------------------------------------------------------------------------ the emitter
def emit(units, *, kind, slug, language, input_sha, clearance, adapter, citations=None) -> dict:
    """The common emitter. `units` are [{"title", "paragraphs": [{"kind", "text"}]}]; ids are assigned here.
    `citations` is keyed "<unit>:<paragraph>" (0-based) and re-keyed by anchor_id in the output."""
    out_units, anchors = [], {}
    for i, u in enumerate(units):
        paras = []
        for j, p in enumerate(u["paragraphs"]):
            aid = str(uuid.uuid5(NAMESPACE, f"{input_sha}:{i}:{j}"))
            anchors[f"{i}:{j}"] = aid
            paras.append({"anchor_id": aid, "kind": p["kind"], "text": p["text"]})
        out_units.append({"unit_id": str(uuid.uuid5(NAMESPACE, f"{input_sha}:{i}")), "title": u["title"],
                          "paragraphs": paras})
    doc = {"language": language, "edition_id": f"x-{kind}-{slug}", "revision_id": f"r-{input_sha[:16]}",
           "content_sha256": hashlib.sha256(json.dumps(out_units, sort_keys=True, ensure_ascii=False)
                                            .encode("utf-8")).hexdigest(),
           "public_domain_evidence": bool(clearance and clearance.get("basis") == "public_domain"),
           "rights": {}, "state": "adapted", "assets": [], "timing_maps": [], "units": out_units,
           "adapter": dict(adapter, version=adapter.get("version", ADAPTER_VERSION))}
    if clearance:
        doc["clearance"] = clearance
    if citations is not None:
        doc["citations"] = {anchors[k]: v for k, v in citations.items()}
    return doc


def write_src(root, doc) -> Path:
    """Atomic write of <root>/make/src.json, only when the bytes differ. Refuses a document with no clearance."""
    if not isinstance(doc, dict) or not doc.get("clearance"):
        raise ValueError("a source with no verified clearance is never written to make/src.json")
    p = Path(root) / "make" / "src.json"
    data = (json.dumps(doc, indent=2, sort_keys=True, ensure_ascii=False) + "\n").encode("utf-8")
    if p.is_file() and p.read_bytes() == data:
        return p
    p.parent.mkdir(parents=True, exist_ok=True)
    # a unique temp name created with O_EXCL beside the target, never a predictable name that could be a planted link
    tmp = p.with_name(f".{p.name}.{uuid.uuid4().hex}.tmp")
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0), 0o644)
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, p)
    except BaseException:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise
    return p


# ------------------------------------------------------------------------------------------------ the text adapter
def _check_script(language: str, blocks: list[dict]) -> None:
    letters = [c for b in blocks for c in b["text"] if c.isalpha()]
    if not letters:
        raise ValueError("the text has no letters")

    def share_of(code):
        _, lo, hi = languages.script(code)
        return sum(lo <= ord(c) <= hi for c in letters) / len(letters)
    own = languages.script(language)
    if own is not None and share_of(language) < 0.5:
        raise ValueError(f"language {language} but only {share_of(language):.0%} of the letters are {own[0]}; "
                         "check --language")
    if own is None:
        for code, (name, _, _) in languages.scripts().items():
            if share_of(code) > 0.5:
                raise ValueError(f"language {language} but {share_of(code):.0%} of the letters are {name}; "
                                 "check --language")


def build_text(path, *, slug: str, language: str, rights_path, policy_path=sourcerights.POLICY) -> dict:
    if language not in _languages():
        raise ValueError(f"language is required and must be one of {', '.join(_languages())} (never inferred); got {language!r}")
    if not isinstance(slug, str) or not cli.SLUG.fullmatch(slug):
        raise ValueError(f"slug {slug!r} must match {cli.SLUG.pattern}")
    p = Path(path)
    if detect(p) != "text":
        raise ValueError(f"{p} is not a text source")
    files, ignored = _files(p)
    sha = input_sha256(p)
    units, dropped, all_blocks = [], [], []
    for f in files:
        try:
            raw = f.read_bytes().decode("utf-8")
        except UnicodeDecodeError as e:
            raise ValueError(f"{f.name} is not UTF-8: {e}") from e
        blocks = parse_markdown(raw) if f.suffix.lower() == ".md" else parse_plain(raw)
        if not blocks:
            raise ValueError(f"{f.name} has no text")
        title = next((b["text"] for b in blocks if b["kind"] == "heading" and _first_h1(raw, b)), None)
        title = title or re.sub(r"[-_]+", " ", f.stem).strip()
        for b in blocks:
            dropped.extend(b.get("links", []))
        all_blocks.extend(blocks)
        units.append({"title": title, "paragraphs": [{"kind": b["kind"], "text": b["text"]} for b in blocks]})
    _check_script(language, all_blocks)

    gate, clearance = {"status": "waiting", "on": "owner", "reasons": []}, None
    if not rights_path:
        gate["reasons"].append(f"no rights evidence: the owner writes an eav.source-rights/1 file and passes it with "
                               f"--rights (see {SCHEMA_NOTE})")
    else:
        try:
            res = sourcerights.check(rights_path, sha, policy_path=policy_path, basis_required=None)
        except ValueError as e:
            gate.update(on="root")
            gate["reasons"].append(str(e))
        else:
            if res["ok"]:
                gate, clearance = {"status": "passed", "on": None, "reasons": []}, res["clearance"]
            else:
                gate["reasons"].extend(res["reasons"])
    adapter = {"id": "text", "version": ADAPTER_VERSION, "input_path": sourcerights.stored_path(p), "input_sha256": sha,
               "evidence_path": sourcerights.stored_path(rights_path) if rights_path else None}
    doc = emit(units, kind="text", slug=slug, language=language, input_sha=sha, clearance=clearance, adapter=adapter)
    return {"doc": doc, "gate": gate, "adapter": adapter, "input_sha256": sha, "ignored": ignored,
            "dropped_links": dropped}


def _first_h1(raw: str, block: dict) -> bool:
    """True when the block is a level-1 heading line."""
    lines = _normalise(raw).split("\n")
    return lines[block["line"] - 1].lstrip().startswith("# ")
