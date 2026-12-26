"""The independent review that stands where a person's review, listen, watch or creative pick used to block (owner,
24 December 2026, OWNER_AMENDMENTS_20261223.md CB/CC: no person in the review loop).

A record is a JSON file under <root>/review/independent/, written by the reviewer:

    {"schema": "eav.independent-review/1", "reviewer": "<model or agent id>", "reviewer_kind": "model"|"agent",
     "maker": "<who made the work>", "at": "<ISO time>", "verdict": "accept"|"reject",
     "subjects": [{"kind": "<what>", "sha256": "<the exact bytes>"}], "checked": ["<what was looked at>"],
     "findings": [{"severity": "high|medium|low|info", "detail": "..."}],
     "listening": "nobody" | {"model": "<id>", "result": "<file under root>", "sha256": "<of that file>"}}

It is never an owner's record: the reviewer is not the maker, is not the owner or a person, and a model is said to have
heard only when the review policy holds a passing known-answer audio control for it in that language (a record
without "languages" was controlled in English) and its result file is cited by hash. Publishing, spending, rights and
a score below a pass mark are not covered: those stay the owner's own words.
"""
import hashlib
import json
import re
from pathlib import Path

from . import gemini_review, provider_spend

SCHEMA = "eav.independent-review/1"
DIR = "review/independent"
KINDS = ("model", "agent")
BLOCKING = ("critical", "high", "medium")
NOBODY = "nobody"
HEX64 = re.compile(r"[0-9a-f]{64}")
NOT_A_REVIEWER = re.compile(r"(?i)\b(owner|proprietor|human|person)\b")
NAMES_A_MACHINE = re.compile(r"(?i)agent|model|review|claude|gemini|gpt|codex")   # a person's name is none of these


def _sha(path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def hearers(language: str = "en", policy=None) -> list:
    """The models whose audio capability record passes (and is unchanged) for this language. [] when none does, or
    when the policy cannot be read: then nobody can hear it."""
    try:
        rv = gemini_review.review_policy(policy if policy is not None else provider_spend.load_policy())
    except Exception:   # an unreadable policy validates nobody
        return []
    lang = str(language or "en").split("-")[0].lower()
    out = []
    for model, info in (rv.get("models") or {}).items():
        cap = (info or {}).get("capability")
        entry = cap.get("audio") if isinstance(cap, dict) else None
        if not isinstance(entry, dict) or lang not in (entry.get("languages") or ["en"]):
            continue
        if gemini_review.capability_problem(dict(rv, capability_gate={"enforced": True}), model, "audio") is None:
            out.append(model)
    return out


def problem(root, doc, audio_language=None, policy=None) -> str | None:
    """Why this record cannot stand for a review, else None."""
    if not isinstance(doc, dict) or doc.get("schema") != SCHEMA:
        return f"not an {SCHEMA} record"
    reviewer, maker = str(doc.get("reviewer") or "").strip(), str(doc.get("maker") or "").strip()
    if not reviewer or not maker:
        return "it names no reviewer or no maker"
    if reviewer.lower() == maker.lower():
        return "the maker cannot approve their own work"
    if doc.get("reviewer_kind") not in KINDS or NOT_A_REVIEWER.search(reviewer) or not NAMES_A_MACHINE.search(reviewer):
        return "the reviewer must be a model or an agent, named as itself"
    if doc.get("owner_quote") is not None or doc.get("quote") is not None:
        return "an independent review carries no owner's words"
    if not str(doc.get("at") or "").strip():
        return "it has no time"
    checked = doc.get("checked")
    if not isinstance(checked, list) or not any(str(c).strip() for c in checked):
        return "it does not say what was checked"
    subjects = doc.get("subjects")
    if not isinstance(subjects, list) or not subjects or not all(
            isinstance(s, dict) and s.get("kind") and HEX64.fullmatch(str(s.get("sha256"))) for s in subjects):
        return "its subjects are not {kind, sha256} rows"
    findings = doc.get("findings", [])
    if not isinstance(findings, list) or not all(isinstance(f, dict) for f in findings):
        return "its findings are not a list"
    heard = doc.get("listening")
    if heard == NOBODY:
        if audio_language is not None and hearers(audio_language, policy):
            return (f"nobody listened, and a validated audio check exists for {audio_language} "
                    f"({', '.join(hearers(audio_language, policy))}): run it and cite its result")
        return None
    if not isinstance(heard, dict):
        return 'listening is "nobody" or {model, result, sha256}'
    model = str(heard.get("model") or "")
    if model not in hearers(audio_language or "en", policy):
        return f"{model or 'no model'} has no validated audio check for {audio_language or 'en'}: record \"nobody\""
    rel = str(heard.get("result") or "")
    path = Path(root) / rel
    if not rel or Path(rel).is_absolute() or ".." in Path(rel).parts or not path.is_file() \
            or _sha(path) != heard.get("sha256"):
        return "the listening result it cites is missing or changed"
    return None


def records(root) -> list:
    """[(path, doc or None)] of every record file."""
    out = []
    for p in sorted((Path(root) / DIR).glob("*.json")):
        try:
            out.append((p, json.loads(p.read_text(encoding="utf-8"))))
        except (OSError, ValueError):
            out.append((p, None))
    return out


def _covers(doc, kind, sha) -> bool:
    return isinstance(doc, dict) and isinstance(doc.get("subjects"), list) and any(
        isinstance(s, dict) and s.get("kind") == kind and s.get("sha256") == sha for s in doc["subjects"])


def find(root, kind: str, sha: str, audio_language=None, policy=None) -> tuple:
    """(accepting review or None, why not). Any review of these exact bytes that rejects them, or lists a finding of
    medium or worse, blocks: the fix is new bytes and a new review."""
    good, why = None, []
    for p, doc in records(root):
        if not _covers(doc, kind, sha):
            continue
        open_ = [f for f in doc.get("findings") or [] if isinstance(f, dict) and f.get("severity") not in ("low", "info")]
        if doc.get("verdict") != "accept" or open_:
            return None, f"{p.name} does not accept it (verdict {doc.get('verdict')!r}, {len(open_)} open finding(s))"
        bad = problem(root, doc, audio_language, policy)
        if bad:
            why.append(f"{p.name}: {bad}")
            continue
        heard = doc["listening"]
        good = {"record": p.relative_to(Path(root)).as_posix(), "record_sha256": _sha(p),
                "reviewer": doc["reviewer"].strip(), "reviewer_kind": doc["reviewer_kind"],
                "maker": doc["maker"].strip(), "at": doc["at"],
                "listening": NOBODY if heard == NOBODY else heard["model"],
                "qc_accepted": [] if heard == NOBODY else [str(k) for k in doc.get("qc_accepted") or []]}
    if good:
        return good, None
    return None, "; ".join(why) or f"no {DIR}/*.json accepts {kind} {sha[:12]}"


def how(kind: str, sha: str) -> str:
    """The one sentence a stopped step says."""
    return (f"an independent model or agent that did not make it writes {DIR}/<name>.json ({SCHEMA}) accepting "
            f"{kind} {sha}")
