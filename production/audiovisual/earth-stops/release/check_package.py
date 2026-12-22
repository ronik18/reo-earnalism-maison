#!/usr/bin/env python3
"""DRAFT v1, not reviewed, not approved.

Fail-closed checker for the release package text of the Earth flagship film (description, titles, chapters).
It reads files only. It never contacts a service and never writes. Exit code 0 only when no check fails; a missing
or unreadable input is a failure, never a skip.

Usage, from the repository root:
    python3 -I production/audiovisual/earth-stops/release/check_package.py
Options give other paths (the tests use small fixtures) and a file of names that must not appear anywhere.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import re
import sys
import unicodedata
from pathlib import Path
from urllib.parse import parse_qsl, urlsplit

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[3]
TITLE_ROOT = HERE.parent
SCRIPT_DIR = REPO / "docs" / "media-studio" / "flagship" / "earth-stops"

# Shot 24's caption, word for word as the owner gave it on 18 December 2026 (contract v3 row R-E7; amendments
# section I). Curly apostrophe (U+2019) and em dash (U+2014) are part of it.
CAPTION = "NASA photograph from the ISS, 8 May 2024 \u2014 an orbital sunset on today\u2019s rotating Earth."
CAPTION_LEAD = "NASA photograph from the ISS"

DESCRIPTION_LIMIT = 5000   # eav/youtube_release.py: description limit in characters
TITLE_LIMIT = 100          # same file: title limit
MAX_HASHTAGS = 3           # the task's rule

PASTE_RE = re.compile(r"<!-- PASTE-BEGIN -->\n(.*?)\n<!-- PASTE-END -->", re.S)
TITLE_LINE_RE = re.compile(r"^(Working title|Alternative title \d+): (.+?)\s*$", re.M)
CHAPTER_LINE_RE = re.compile(r"^(\d+:\d{2}(?::\d{2})?) (.+?)\s*$", re.M)

OVERCLAIM = [
    r"NASA confirms?", r"NASA proves?", r"NASA says", r"NASA reveals?", r"according to NASA", r"NASA[- ]approved",
    r"NASA[- ]backed", r"official NASA", r"scientists? (?:prove|proves|proved|confirm|confirms|confirmed|agree)",
    r"experts? agree", r"will happen", r"will end", r"will die", r"guarantee[ds]?", r"proven", r"\bproves?\b",
    r"the truth about", r"what really happens", r"the real answer", r"doomsday", r"end of the world",
    r"shocking", r"you won'?t believe", r"viral", r"\bincome\b", r"\brevenue\b", r"\bearn(?:ing|ings)?\b",
]
DISCLOSURE = {
    "synthetic voice": r"synthetic voice",
    "AI-generated music": r"music[^.\n]{0,40}AI-generated|AI-generated[^.\n]{0,40}music",
    "computer renders": r"computer renders?",
    "one real photograph": r"real photograph",
    "script AI assistance": r"AI assistance",
    "illustrations are not measurements": r"illustrations?,? not measurements",
}
NON_ENDORSEMENT = r"does not endorse|reviewed or endorsed"

LEAK_KEY_PARAMS = {
    "sig", "signature", "token", "key", "apikey", "api_key", "secret", "expires", "credential", "policy", "auth",
    "access_token", "session", "se", "sv", "sp", "sr", "sas", "x-amz-signature", "x-amz-credential", "x-goog-signature",
    "x-goog-credential", "x-amz-security-token", "x-amz-expires",
}
LEAK_PATTERNS = {
    "secret-like string": re.compile(r"sk-[A-Za-z0-9_-]{20,}|AIza[0-9A-Za-z_-]{30,}|ghp_[A-Za-z0-9]{30,}|xi-api-key|"
                                     r"-----BEGIN|Bearer\s+[A-Za-z0-9._-]{20,}"),
    "key or token assignment": re.compile(r"(?i)\b(?:api[_-]?key|secret|password|token)\s*[:=]\s*\S{8,}"),
    "account figure": re.compile(r"(?i)\b(?:balance|remaining credits?|credits? (?:left|remaining|used)|account (?:usage|spend)|"
                                 r"monthly (?:spend|cap))\b|(?:US\$|USD|\$)\s?\d"),
    "e-mail address": re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}"),
    "private path": re.compile(r"(?:^|[\s(\"'`])(?:/home/|/Users/|/root/|/tmp/|[A-Za-z]:\\)"),
}
URL_RE = re.compile(r"https?://[^\s)\]>\"'`]+")


class Problems(list):
    def add(self, check: str, message: str) -> None:
        self.append((check, message))


def norm(s: str) -> str:
    s = s.replace("\u2019", "'").replace("\u2018", "'")
    return re.sub(r"\s+", " ", s).strip().lower()


def read_text(path: Path, problems: Problems, check: str) -> str | None:
    try:
        return path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as e:
        problems.add(check, f"cannot read {path.name}: {e.__class__.__name__}")
        return None


def read_json(path: Path, problems: Problems, check: str):
    text = read_text(path, problems, check)
    if text is None:
        return None
    try:
        return json.loads(text)
    except ValueError as e:
        problems.add(check, f"{path.name} is not valid JSON: {e}")
        return None


def load_module(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


# ---------------------------------------------------------------- inputs

def paste_block(release: Path, problems: Problems) -> str | None:
    text = read_text(release / "description-youtube-v1.md", problems, "description")
    if text is None:
        return None
    found = PASTE_RE.findall(text)
    if len(found) != 1:
        problems.add("description", f"expected exactly one PASTE-BEGIN/PASTE-END block, found {len(found)}")
        return None
    return found[0]


def script_ids(path: Path, problems: Problems) -> list[str]:
    text = read_text(path, problems, "sources")
    if text is None:
        return []
    if "## HOOK" not in text or "## Count block" not in text:
        problems.add("sources", "the script has no HOOK heading or no Count block heading")
        return []
    body = text.split("## HOOK", 1)[1].split("## Count block", 1)[0]
    ids: list[str] = []
    for m in re.finditer(r"\[([^\]]+)\]\s*$", body, re.M):
        for x in m.group(1).split(","):
            x = x.strip()
            if re.match(r"^[FP]-\d", x) and x not in ids:
                ids.append(x)
    if not ids:
        problems.add("sources", "the script cites no source row")
    return ids


def ledger_rows(path: Path, problems: Problems) -> dict[str, list[list[str]]]:
    text = read_text(path, problems, "sources")
    rows: dict[str, list[list[str]]] = {}
    if text is None:
        return rows
    for line in text.split("\n"):
        m = re.match(r"^\|\s*([FP]-[\d.]+)\s*\|", line)
        if m:
            rows.setdefault(m.group(1), []).append([c.strip() for c in line.strip().strip("|").split("|")])
    return rows


# ---------------------------------------------------------------- checks

def check_sources(desc: str, ids: list[str], rows, labels_doc, problems: Problems) -> None:
    labels = (labels_doc or {}).get("labels")
    if not isinstance(labels, dict):
        problems.add("sources", "source-labels file has no labels object")
        return
    nd = norm(desc)
    for sid in ids:
        if sid not in rows:
            problems.add("sources", f"{sid}: cited by the script but not a row of the source register")
            continue
        cells = [c for r in rows[sid] for c in [r]]
        if not any(len(c) > 7 and c[7] == "opened" for c in cells):
            problems.add("sources", f"{sid}: the register row is not marked opened")
        if sid not in labels or not isinstance(labels[sid], list) or not labels[sid]:
            problems.add("sources", f"{sid}: no label strings in source-labels")
            continue
        row_text = norm(" ".join(c[4] + " " + c[5] for c in cells if len(c) > 6))
        row_urls = {u.strip() for c in cells if len(c) > 6 for u in c[6].split(";")}
        for needle in labels[sid]:
            if not isinstance(needle, str) or not needle.strip():
                problems.add("sources", f"{sid}: an empty label string")
                continue
            if needle.startswith("http"):
                if needle not in row_urls:
                    problems.add("sources", f"{sid}: label address is not an address of that register row: {needle}")
            elif norm(needle) not in row_text:
                problems.add("sources", f"{sid}: label text is not in that row's own title or publisher: {needle!r}")
            if norm(needle) not in nd:
                problems.add("sources", f"{sid}: not in the description: {needle!r}")


_UNUSED = re.compile(r"(?i)\b(?:not used|unused|not in the film|working copies and registration checks)\b")


def row_is_used(row: dict) -> bool:
    """A rights row is demanded in the description unless it says it is not in the film: `used` false, an empty
    `used_in`, or a `used_in` that says so. A row with no `used_in` key (older drafts) counts as used: fail closed."""
    if row.get("used") is False:
        return False
    if "used_in" not in row:
        return True
    u = row.get("used_in")
    if isinstance(u, list):
        u = " ".join(str(x) for x in u)
    if not isinstance(u, str) or not u.strip():
        return False
    return not _UNUSED.search(u)


def check_credits(desc: str, asset_files: list[Path], problems: Problems) -> list[str]:
    """Returns the attribution lines of the rights rows whose source publishes its own conditions of use."""
    nd = norm(desc)
    seen = 0
    lines: list[str] = []
    for path in asset_files:
        doc = read_json(path, problems, "credits")
        if doc is None:
            continue
        rows = doc.get("assets") if isinstance(doc, dict) else None
        if not isinstance(rows, list):
            problems.add("credits", f"{path.name} has no assets list")
            continue
        for r in rows:
            att = r.get("attribution") if isinstance(r, dict) else None
            if isinstance(att, str) and att.strip():
                seen += 1
                if r.get("origin") == "third_party_published_conditions":
                    lines.append(att.strip())
                if norm(att) not in nd:
                    problems.add("credits", f"attribution of rights row {r.get('id')!r} is not in the description, word for word")
            # required_credits (placement "description") of every row used in the film must be in the description,
            # word for word; a malformed entry or a missing/altered string is a refusal naming the row.
            req = r.get("required_credits") if isinstance(r, dict) else None
            if req is None or not isinstance(r, dict) or not row_is_used(r):
                continue
            if not isinstance(req, list):
                problems.add("credits", f"required_credits of rights row {r.get('id')!r} is not a list")
                continue
            for c in req:
                if not isinstance(c, dict) or not isinstance(c.get("text"), str) or not c["text"].strip() \
                        or c.get("placement") not in ("description", "on_screen", "end_card"):
                    problems.add("credits", f"a required credit of rights row {r.get('id')!r} is malformed")
                    continue
                if c["placement"] != "description":
                    continue          # on-screen and end-card credits are read on the master, not in the text
                if norm(c["text"]) not in nd:
                    problems.add("credits", f"required description credit of rights row {r.get('id')!r} is not in the description, word for word: {c['text'][:60]!r}")
                elif r.get("origin") == "third_party_published_conditions":
                    lines.append(c["text"].strip())
    if seen == 0:
        problems.add("credits", "no rights row asks for attribution: refusing to pass on an empty ledger")
    if not re.search(NON_ENDORSEMENT, desc):
        problems.add("credits", "the description has no non-endorsement line")
    return lines


def chapters_file(release: Path) -> str:
    """The package's current chapter list: version 2 where it exists, else version 1."""
    return "chapters-v2.json" if (release / "chapters-v2.json").is_file() else "chapters-v1.json"


def check_chapters(release: Path, desc: str, timing_path, contract_path, problems: Problems) -> None:
    name = chapters_file(release)
    doc = read_json(release / name, problems, "chapters")
    if doc is None:
        return
    mc = load_module(HERE / "make_chapters.py", "make_chapters_for_check")
    for p in mc.validate(doc):
        problems.add("chapters", p)
    ch = doc.get("chapters") if isinstance(doc.get("chapters"), list) else []
    from_desc = [f"{a} {b}" for a, b in CHAPTER_LINE_RE.findall(desc)]
    from_json = [f"{c.get('label')} {c.get('title')}" for c in ch]
    if from_desc != from_json:
        problems.add("chapters", "the chapter lines of the description differ from " + name)
    if timing_path is not None and contract_path is not None:
        timing = read_json(timing_path, problems, "chapters")
        contract = read_json(contract_path, problems, "chapters")
        if timing is not None and contract is not None:
            try:
                again = mc.build(timing, contract, str(doc.get("made_at")))
            except Exception as e:  # noqa: BLE001 - any failure to re-derive is a failure of the check
                problems.add("chapters", f"cannot re-derive the chapters from the timing file: {e}")
            else:
                if [(c["start_s"], c["title"]) for c in again["chapters"]] != [(c.get("start_s"), c.get("title")) for c in ch]:
                    problems.add("chapters", name + " is not what make_chapters.py derives from the timing file")
                if again["film_end_s"] != doc.get("film_end_s"):
                    problems.add("chapters", "film_end_s differs from the timing file")


def check_disclosure(desc: str, problems: Problems, credit_lines: list[str] | None = None) -> None:
    for name, pat in DISCLOSURE.items():
        if not re.search(pat, desc, re.I):
            problems.add("disclosure", f"the description lacks: {name}")
    if "today's Earth" not in desc.replace("\u2019", "'"):
        problems.add("disclosure", "the description does not say the photograph shows today's Earth")
    # The initials stay refused everywhere (fail-closed fallback of the script clearance, section 7) with one
    # exemption: a description line that IS, word for word and whole, the attribution line, or a required credit
    # placed in the description, of a rights row whose source publishes its own conditions (owner, 18 December
    # 2026, section N: "all required NASA/NOAA credits").
    # A credit line set inside another sentence, a reworded credit, a source citation, a label or the
    # non-endorsement line gets no exemption.
    exempt = {line for line in (credit_lines or []) if line}
    rest = "\n".join(line for line in URL_RE.sub("", desc).splitlines() if line.strip() not in exempt)
    if re.search(r"(?<![A-Za-z])NOAA(?![A-Za-z])", rest):
        problems.add("noaa", "agency initials NOAA appear in the description outside a rights row's own credit line "
                             "(fail-closed fallback of the script clearance, section 7)")


def check_reference(desc: str, problems: Problems) -> None:
    nd = norm(desc)
    for need in ("renaud deguen", "marine lasbleis", "fluid dynamics of earth's core", "2019", "arxiv:1905.10416"):
        if need not in nd:
            problems.add("lecture_notes", f"the complete reference of the lecture notes lacks {need!r} (contract row R-E6)")


def check_format(desc: str, titles: list[tuple[str, str]], problems: Problems) -> None:
    if len(desc) > DESCRIPTION_LIMIT:
        problems.add("format", f"description is {len(desc)} characters, limit {DESCRIPTION_LIMIT}")
    if "<" in desc or ">" in desc:
        problems.add("format", "description contains an angle bracket (the upload record refuses it)")
    if desc != unicodedata.normalize("NFC", desc) or desc != desc.strip():
        problems.add("format", "description is not NFC-normalised or has outer whitespace")
    tags = re.findall(r"(?<![\w&])#\w+", desc)
    if len(tags) > MAX_HASHTAGS:
        problems.add("format", f"{len(tags)} hashtags, at most {MAX_HASHTAGS}")
    for kind, t in titles:
        if len(t) > TITLE_LIMIT or "<" in t or ">" in t:
            problems.add("format", f"{kind}: over {TITLE_LIMIT} characters or has an angle bracket")


def read_titles(release: Path, contract_title, problems: Problems) -> list[tuple[str, str]]:
    text = read_text(release / "titles-and-thumbnail-v1.md", problems, "titles")
    if text is None:
        return []
    found = TITLE_LINE_RE.findall(text)
    working = [t for k, t in found if k == "Working title"]
    alts = [t for k, t in found if k.startswith("Alternative")]
    if len(working) != 1:
        problems.add("titles", f"expected one 'Working title:' line, found {len(working)}")
    if len(alts) != 4:
        problems.add("titles", f"expected four 'Alternative title n:' lines, found {len(alts)}")
    if contract_title and working and working[0] != contract_title:
        problems.add("titles", "the working title is not the title of the frozen contract")
    if len(set(t for _, t in found)) != len(found):
        problems.add("titles", "two titles are the same")
    return found


def check_overclaim(texts: dict[str, str], problems: Problems) -> None:
    for name, text in texts.items():
        for pat in OVERCLAIM:
            m = re.search(pat, text, re.I)
            if m:
                problems.add("overclaim", f"{name}: contains {m.group(0)!r}")


def check_caption(files: dict[str, str], problems: Problems) -> None:
    for name, text in files.items():
        for m in re.finditer(re.escape(CAPTION_LEAD), text):
            if text[m.start():m.start() + len(CAPTION)] != CAPTION:
                problems.add("caption", f"{name}: shot 24's caption is not quoted word for word at offset {m.start()}")


def check_leaks(files: dict[str, str], forbidden: list[str], problems: Problems) -> None:
    for name, text in files.items():
        for url in URL_RE.findall(text):
            parts = urlsplit(url)
            if parts.username or parts.password or "@" in parts.netloc:
                problems.add("leaks", f"{name}: address with credentials in it: {url[:60]}")
            for k, v in parse_qsl(parts.query, keep_blank_values=True):
                if k.lower() in LEAK_KEY_PARAMS or len(v) >= 24:
                    problems.add("leaks", f"{name}: address with a signature, key or long token in its query: {url[:60]}")
        for label, rx in LEAK_PATTERNS.items():
            m = rx.search(text)
            if m:
                problems.add("leaks", f"{name}: {label}: {m.group(0).strip()[:40]!r}")
        low = norm(text)
        for who in forbidden:
            if who and norm(who) in low:
                problems.add("names", f"{name}: contains a name that must not appear")


# ---------------------------------------------------------------- driver

def run(release: Path, script: Path, sources: Path, assets: list[Path], timing, contract, labels: Path,
        forbidden: list[str]) -> Problems:
    problems = Problems()
    for need in ("description-youtube-v1.md", "titles-and-thumbnail-v1.md", chapters_file(release)):
        if not (release / need).is_file():
            problems.add("files", f"missing {need}")
    desc = paste_block(release, problems)
    contract_doc = read_json(contract, problems, "titles") if contract is not None else None
    titles = read_titles(release, (contract_doc or {}).get("title") if isinstance(contract_doc, dict) else None, problems)
    labels_doc = read_json(labels, problems, "sources")
    ids = script_ids(script, problems)
    rows = ledger_rows(sources, problems)
    if desc is not None:
        check_sources(desc, ids, rows, labels_doc, problems)
        credit_lines = check_credits(desc, assets, problems)
        check_chapters(release, desc, timing, contract, problems)
        check_disclosure(desc, problems, credit_lines)
        check_reference(desc, problems)
        check_format(desc, titles, problems)
        check_overclaim({"description": desc, **{f"{k}": t for k, t in titles}}, problems)
    # every text file of the package, not only the description: caption exactness and leaks
    files: dict[str, str] = {}
    for p in sorted(release.rglob("*")):
        if p.is_file() and p.suffix in (".md", ".json", ".txt") and "tests" not in p.relative_to(release).parts:
            t = read_text(p, problems, "files")
            if t is not None:
                files[str(p.relative_to(release))] = t
    check_caption(files, problems)
    check_leaks(files, forbidden, problems)
    return problems


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--release-dir", type=Path, default=HERE)
    ap.add_argument("--script", type=Path, default=SCRIPT_DIR / "script-v7.7.md")
    ap.add_argument("--sources", type=Path, default=SCRIPT_DIR / "sources.md")
    ap.add_argument("--assets", type=Path, action="append",
                    help="rights file with an assets list; repeatable (default: rights/assets.json, sound/music-rights-draft-v1.json)")
    ap.add_argument("--timing", type=Path, default=TITLE_ROOT / "timing" / "timing-v7.json")
    ap.add_argument("--contract", type=Path, default=TITLE_ROOT / "prove" / "contract-v3.json")
    ap.add_argument("--labels", type=Path, default=HERE / "source-labels-v1.json")
    ap.add_argument("--forbidden-names-file", type=Path, default=None,
                    help="one name per line that must appear in no file of the package; kept outside the repository")
    a = ap.parse_args(argv)
    assets = a.assets or [TITLE_ROOT / "rights" / "assets.json", TITLE_ROOT / "sound" / "music-rights-draft-v1.json"]
    forbidden: list[str] = []
    if a.forbidden_names_file is not None:
        forbidden = [ln.strip() for ln in a.forbidden_names_file.read_text(encoding="utf-8").splitlines() if ln.strip()]
    problems = run(a.release_dir, a.script, a.sources, assets, a.timing, a.contract, a.labels, forbidden)
    for check, message in problems:
        print(f"FAIL {check}: {message}")
    print("package check: " + ("FAILED, " + str(len(problems)) + " problem(s)" if problems else "passed"))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
