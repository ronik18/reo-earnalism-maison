"""The `series` adapter: a knowledge series (outline, a cited script per episode) to the export shape `init` validates.

Pure, like `sources.build_text`: it reads files and returns a document plus a gate verdict, and writes nothing. It never
writes a script, a fact-check or a sign-off. The reviewer supplies `factcheck.json` beside the outline; the owner
supplies the script sign-off (`eav.source-rights/1`, basis `owned_original`). This module only verifies them.

Outline (`outline.md`): a JSON object between two `---` lines, then free notes that are never spoken:
  {"schema": "eav.series-outline/1", "title", "language", "episodes": [{"n", "title", "script": "episodes/NN.md"}],
   "sources": [{"n", "ref"}]}
Scripts use the `sources.parse_markdown` subset plus two things: a citation marker `[n]` that names an outline source (it
is stripped from the spoken text) and `<!-- story -->` on the line above a block of narrative framing that makes no
claim. Every paragraph needs a citation unless it is a story block.

Fact-check (`factcheck.json`): {"schema": "eav.series-factcheck/1", "scripts_sha256", "by", "role": "reviewer",
"claims": [{"anchor_index", "n", "verdict": "supported|unsupported|unclear", "note"}]}. `anchor_index` is the 0-based
position of the paragraph among all emitted paragraphs (episode heading paragraphs included), in episode order. Every
(paragraph, citation) pair must have a `supported` verdict; a pair with no verdict is unreviewed and waits."""
import hashlib
import json
import re
from pathlib import Path

from . import cli, sourcerights, sources

OUTLINE_SCHEMA = "eav.series-outline/1"
FACTCHECK_SCHEMA = "eav.series-factcheck/1"
VERDICTS = ("supported", "unsupported", "unclear")
FACTCHECK_NAME = "factcheck.json"
STORY = re.compile(r"^[ \t]*<!--[ \t]*story[ \t]*-->[ \t]*$")
MARKER = re.compile(r"[ \t]*\[(\d+)\]")


# ------------------------------------------------------------------------------------------------ outline
def parse_outline(outline_path) -> dict:
    p = Path(outline_path)
    sources.guard_input(p)
    try:
        raw = p.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as e:
        raise ValueError(f"outline {p} is unreadable: {e}") from e
    m = re.match(r"\A---[ \t]*\n(.*?)\n---[ \t]*(?:\n|\Z)", raw.lstrip("﻿"), re.S)
    if not m:
        raise ValueError(f"outline {p} needs a JSON front matter between two --- lines")
    try:
        d = json.loads(m.group(1))
    except ValueError as e:
        raise ValueError(f"outline {p} front matter is not valid JSON: {e}") from e
    if not isinstance(d, dict) or d.get("schema") != OUTLINE_SCHEMA:
        raise ValueError(f"outline schema must be {OUTLINE_SCHEMA}")
    if not isinstance(d.get("title"), str) or not d["title"].strip():
        raise ValueError("outline needs a title")
    srcs = d.get("sources")
    if not isinstance(srcs, list) or not srcs:
        raise ValueError("outline needs sources: [{n, ref}]")
    seen = set()
    for s in srcs:
        if (not isinstance(s, dict) or type(s.get("n")) is not int or not isinstance(s.get("ref"), str)
                or not s["ref"].strip() or s["n"] in seen):
            raise ValueError(f"outline source {s!r} needs a unique integer n and a non-empty ref")
        seen.add(s["n"])
    eps = d.get("episodes")
    if not isinstance(eps, list) or not eps:
        raise ValueError("outline needs episodes: [{n, title, script}]")
    nums = set()
    for e in eps:
        if (not isinstance(e, dict) or type(e.get("n")) is not int or e["n"] in nums
                or not isinstance(e.get("title"), str) or not e["title"].strip()
                or not isinstance(e.get("script"), str) or not e["script"].strip()):
            raise ValueError(f"outline episode {e!r} needs a unique integer n, a title and a script path")
        sp = Path(e["script"])
        if sp.is_absolute() or ".." in sp.parts:
            raise ValueError(f"episode {e['n']} script {e['script']} must be a path inside the outline's folder")
        nums.add(e["n"])
    return d


def _script_path(outline_path, e) -> Path:
    f = Path(outline_path).parent / e["script"]
    if not f.is_symlink() and not f.is_file():
        raise ValueError(f"episode {e['n']} script {e['script']} not found")
    sources.guard_input(f)
    return f


def scripts_sha256(outline_path) -> str:
    """What the sign-off binds: sha256 over one framed record per file, the outline then each episode script in episode
    order. A record is `<label>\\0<byte length>\\0<sha256 of the bytes>\\n` where the label is `outline` or the script's path
    inside the outline's folder, so moving bytes from one script to another (or renaming a script) changes the hash."""
    d = parse_outline(outline_path)
    h = hashlib.sha256()

    def frame(label: str, data: bytes) -> None:
        h.update(f"{label}\0{len(data)}\0{hashlib.sha256(data).hexdigest()}\n".encode("utf-8"))

    frame("outline", Path(outline_path).read_bytes())
    for e in d["episodes"]:
        frame(Path(e["script"]).as_posix(), _script_path(outline_path, e).read_bytes())
    return h.hexdigest()


# ------------------------------------------------------------------------------------------------ scripts
def parse_script(text: str, sources_by_n: dict, name: str = "script") -> tuple[list[dict], dict]:
    """(blocks as `sources.parse_markdown`, {block_index: [{n, ref}]}). Markers are stripped from the spoken text."""
    lines = sources._normalise(text).split("\n")
    story_lines = []
    for i, ln in enumerate(lines):
        if STORY.match(ln):
            story_lines.append(i + 1)
            lines[i] = ""
    blocks = sources.parse_markdown("\n".join(lines))
    story_blocks = set()
    for sl in story_lines:
        nxt = next((i for i, b in enumerate(blocks) if b["line"] > sl), None)
        if nxt is None:
            raise ValueError(f"{name} line {sl}: a story marker with no block after it")
        story_blocks.add(nxt)
    cites: dict[int, list] = {}
    for i, b in enumerate(blocks):
        ns = [int(n) for n in MARKER.findall(b["text"])]
        for n in ns:
            if n not in sources_by_n:
                raise ValueError(f"{name} line {b['line']}: citation [{n}] is not an outline source "
                                 f"(sources: {sorted(sources_by_n)})")
        b["text"] = " ".join(MARKER.sub("", b["text"]).split()) if b["kind"] != "verse" else \
            "\n".join(" ".join(MARKER.sub("", ln).split()) for ln in b["text"].split("\n"))
        if ns:
            cites[i] = [{"n": n, "ref": sources_by_n[n]} for n in dict.fromkeys(ns)]
        elif i not in story_blocks:
            # paragraphs, verse blocks (`>`) and headings are all spoken or titled text that can carry a claim: none may
            # go uncited unless the owner marks it narrative framing
            what = {"paragraph": "a paragraph", "verse": "a verse block", "heading": "a heading"}[b["kind"]]
            words = " ".join(b["text"].split()[:6])
            raise ValueError(f"{name} line {b['line']}: {what} with no citation (\"{words}...\"); cite a source "
                             "[n] or mark narrative framing with <!-- story --> above it")
    return blocks, cites


# ------------------------------------------------------------------------------------------------ the reviewer's fact-check
def _factcheck_reasons(path: Path, sha: str, claims: list[tuple[int, int]]) -> list[str]:
    if not path.is_file():
        return [f"no {FACTCHECK_NAME} beside the outline: the reviewer fact-checks every claim and supplies it "
                f"(schema {FACTCHECK_SCHEMA}, scripts_sha256 {sha})"]
    try:
        d = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        return [f"{FACTCHECK_NAME} unreadable: {e}"]
    if not isinstance(d, dict):
        return [f"{FACTCHECK_NAME} is not an object"]
    reasons = []
    if d.get("schema") != FACTCHECK_SCHEMA:
        reasons.append(f"{FACTCHECK_NAME} schema must be {FACTCHECK_SCHEMA}")
    if d.get("scripts_sha256") != sha:
        reasons.append(f"{FACTCHECK_NAME} scripts_sha256 {d.get('scripts_sha256')} != the scripts now ({sha}); "
                       "the reviewer must fact-check the current scripts")
    if d.get("role") != "reviewer":
        reasons.append(f"{FACTCHECK_NAME} role must be reviewer, got {d.get('role')!r}")
    if not isinstance(d.get("by"), str) or not d["by"].strip():
        reasons.append(f"{FACTCHECK_NAME} has no reviewer name in by")
    rows = d.get("claims") if isinstance(d.get("claims"), list) else []
    verdict: dict = {}
    for r in rows:
        if not isinstance(r, dict) or type(r.get("anchor_index")) is not int or type(r.get("n")) is not int:
            reasons.append(f"fact-check row {r!r} needs integer anchor_index and n")
            continue
        if r.get("verdict") not in VERDICTS:
            reasons.append(f"anchor {r['anchor_index']} [{r['n']}]: verdict {r.get('verdict')!r} is not one of {VERDICTS}")
            continue
        key = (r["anchor_index"], r["n"])
        if verdict.get(key) in (None, "supported"):
            verdict[key] = r["verdict"]
    for a, n in claims:
        v = verdict.get((a, n))
        if v is None:
            reasons.append(f"anchor {a} [{n}] not reviewed")
        elif v != "supported":
            reasons.append(f"anchor {a} [{n}] is {v}")
    return reasons


# ------------------------------------------------------------------------------------------------ the adapter
def build_series(outline_path, *, slug: str, language: str, rights_path, policy_path=sourcerights.POLICY) -> dict:
    if language not in sources._languages():
        raise ValueError(f"language is required and must be one of {', '.join(sources._languages())} "
                         f"(never inferred); got {language!r}")
    if not isinstance(slug, str) or not cli.SLUG.fullmatch(slug):
        raise ValueError(f"slug {slug!r} must match {cli.SLUG.pattern}")
    op = Path(outline_path)
    if sources.detect(op, series=True) != "series":
        raise ValueError(f"{op} is not a series outline")
    d = parse_outline(op)
    if d.get("language") != language:
        raise ValueError(f"outline language {d.get('language')!r} != {language!r}; they must agree")
    refs = {s["n"]: s["ref"] for s in d["sources"]}
    sources.guard_total([sources.guard_input(op)] + [sources.guard_input(_script_path(op, e)) for e in d["episodes"]],
                        f"series {op}")
    sha = scripts_sha256(op)
    units, cites, all_blocks, flat = [], {}, [], 0
    claims: list[tuple[int, int]] = []
    dropped: list = []
    for ui, e in enumerate(d["episodes"]):
        f = _script_path(op, e)
        try:
            text = f.read_bytes().decode("utf-8")
        except UnicodeDecodeError as e2:
            raise ValueError(f"{e['script']} is not UTF-8: {e2}") from e2
        blocks, bc = parse_script(text, refs, name=e["script"])
        if not blocks:
            raise ValueError(f"{e['script']} has no text")
        title = f"{e['n']}. {e['title'].strip()}"
        paras = [{"kind": "heading", "text": e["title"].strip()}]
        paras += [{"kind": b["kind"], "text": b["text"]} for b in blocks]
        for bi, cl in bc.items():
            cites[f"{ui}:{bi + 1}"] = cl
            claims.extend((flat + bi + 1, c["n"]) for c in cl)
        for b in blocks:
            dropped.extend(b.get("links", []))
        all_blocks.extend(blocks)
        flat += len(paras)
        units.append({"title": title, "paragraphs": paras})
    sources._check_script(language, all_blocks)

    gate, clearance = {"status": "waiting", "on": None, "reasons": []}, None
    fc = _factcheck_reasons(op.parent / FACTCHECK_NAME, sha, claims)
    if fc:
        gate.update(on="reviewer", reasons=fc)
    elif not rights_path:
        gate.update(on="owner", reasons=[f"no script sign-off: the owner signs the scripts off with an eav.source-rights/1 "
                                         f"file (basis owned_original, input_sha256 {sha}) and passes it with --rights "
                                         f"(see {sources.SCHEMA_NOTE})"])
    else:
        try:
            res = sourcerights.check(rights_path, sha, policy_path=policy_path, basis_required="owned_original")
        except ValueError as e:
            gate.update(on="root", reasons=[str(e)])
        else:
            if res["ok"]:
                gate, clearance = {"status": "passed", "on": None, "reasons": []}, res["clearance"]
            else:
                gate.update(on="owner", reasons=res["reasons"])
    adapter = {"id": "series", "version": sources.ADAPTER_VERSION, "input_path": sourcerights.stored_path(op),
               "input_sha256": sha, "evidence_path": sourcerights.stored_path(rights_path) if rights_path else None}
    doc = sources.emit(units, kind="series", slug=slug, language=language, input_sha=sha, clearance=clearance,
                       adapter=adapter, citations=cites)
    return {"doc": doc, "gate": gate, "adapter": adapter, "input_sha256": sha, "ignored": [], "dropped_links": dropped}
