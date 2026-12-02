"""Look-book period check: period-wrong details in a title's world bible and stills prompts, found before
any still is made. The lexicon (references/period-lexicons.json) is keyed by period id; the world bible's
"period" field selects it, and the first entry is the default. The lexicon's "bible_fields" lists the bible
fields that are read; it is not a period."""
# calibration: references/calibration/provenance.json "periodcheck"
import hashlib
import json
import re
from pathlib import Path

LEXICON_PATH = Path(__file__).resolve().parents[2] / "references" / "period-lexicons.json"
OVERRIDE_PREFIX = "period:"          # picks/gate-overrides.json {"period:<term>": "<reason>"}
FIELDS_KEY = "bible_fields"          # the lexicon's own key: the bible fields to read, not a period
EXTRA_FIELDS_KEY = "period_check_fields"   # a world bible may name more fields to scan, never fewer
NEGATORS = {"no", "not", "without", "never", "none", "nor"}
_CLAUSE_END = re.compile(r"[.;:,!?\n]")


def periods(lexicon: dict) -> list:
    """The period ids of the lexicon, in file order (its "bible_fields" entry is not one)."""
    return [k for k in lexicon if k != FIELDS_KEY]


def bible_fields(lexicon: dict, bible: dict = None) -> tuple:
    """The bible fields the check reads: the lexicon's "bible_fields", plus any the world bible names in
    "period_check_fields". A bible adds fields and never removes one."""
    fields = lexicon.get(FIELDS_KEY) if isinstance(lexicon, dict) else None
    if not isinstance(fields, list) or not fields or not all(isinstance(f, str) and f for f in fields):
        raise ValueError(f"references/period-lexicons.json \"{FIELDS_KEY}\" must be a non-empty list of bible "
                         f"field names; got {fields!r}")
    extra = (bible or {}).get(EXTRA_FIELDS_KEY)
    out = list(fields)
    for f in (extra if isinstance(extra, list) else ()):
        if isinstance(f, str) and f and f not in out:
            out.append(f)
    return tuple(out)


def load_lexicon(path=None) -> dict:
    return json.loads(Path(path or LEXICON_PATH).read_text(encoding="utf-8"))


def lexicon_sha256(lexicon: dict, period: str) -> str:
    """sha256 of one period's entry (canonical JSON), recorded in the job manifest."""
    entry = json.dumps(lexicon[period], sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(entry.encode("utf-8")).hexdigest()


def period_of(bible: dict, lexicon: dict) -> str:
    known = periods(lexicon)
    period = (bible or {}).get("period") or known[0]
    if period not in known:
        raise ValueError(f"world bible period {period!r} is not in the period lexicon "
                         f"({', '.join(known)}); add it to references/period-lexicons.json")
    return period


def bible_texts(bible: dict, lexicon: dict = None) -> dict:
    """{where: text} of the bible fields the check reads (bible_fields: the lexicon's list plus the bible's own
    period_check_fields) and the character lines."""
    lexicon = load_lexicon() if lexicon is None else lexicon
    out = {f: bible[f] for f in bible_fields(lexicon, bible) if isinstance(bible.get(f), str)}
    chars = bible.get("characters")
    for name, c in (chars.items() if isinstance(chars, dict) else ()):
        for field in ("description", "appearance"):
            if isinstance(c, dict) and isinstance(c.get(field), str):
                out[f"characters.{name}.{field}"] = c[field]
    return out


def _negated(text: str, start: int) -> bool:
    """A term in the same clause, within three words after a negator, is described away, not drawn."""
    clause = _CLAUSE_END.split(text[:start])[-1].lower()
    words = re.findall(r"[a-z']+", clause)[-3:]
    return any(w in NEGATORS or w.endswith("n't") for w in words)


def check(texts: dict, lexicon: dict, period: str = None) -> list:
    """Findings [{"where", "term", "reason", "suggest"}] for every period-wrong term in texts {where: text}.
    Word-boundary match (a plural matches its singular); a negated term ("no wires") is not flagged here, the
    stills builder refuses the negative word itself. The longest term wins where terms overlap."""
    entry = lexicon[period or periods(lexicon)[0]]
    findings = []
    for where, text in texts.items():
        spans = []
        for t in sorted(entry["terms"], key=lambda t: -len(t["term"])):
            for m in re.finditer(rf"\b{re.escape(t['term'])}(?:s|es)?\b", text, re.IGNORECASE):
                if any(m.start() < b and a < m.end() for a, b in spans) or _negated(text, m.start()):
                    continue
                spans.append((m.start(), m.end()))
                findings.append({"where": where, "term": t["term"], "reason": t["reason"],
                                 "suggest": t["suggest"]})
    return findings


def overrides(root) -> dict:
    """{term: reason} of the "period:<term>" entries with a reason in picks/gate-overrides.json."""
    path = Path(root) / "picks" / "gate-overrides.json"
    if not path.is_file():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except ValueError as e:
        raise ValueError(f"{path} is not valid JSON ({e}); fix it before any override is read") from None
    if not isinstance(data, dict):
        raise ValueError(f"{path} must be a JSON object of \"<key>\": \"<reason>\" entries, not "
                         f"{type(data).__name__}")
    return {k[len(OVERRIDE_PREFIX):]: v for k, v in data.items()
            if k.startswith(OVERRIDE_PREFIX) and isinstance(v, str) and v.strip()}


def refuse_unless_overridden(findings: list, root) -> list:
    """The findings with no recorded reason; the overridden terms are returned apart for the manifest."""
    allowed = overrides(root)
    return [f for f in findings if f["term"] not in allowed]


def describe(findings: list) -> str:
    return "\n".join(f"  {f['where']}: {f['term']!r}: {f['reason']} (use: {f['suggest']})" for f in findings)
