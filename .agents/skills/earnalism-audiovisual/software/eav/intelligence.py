"""The production-intelligence ledger: what the programme has learned, one short entry per idea, with its status and
evidence (owner, 18 Dec 2026, section O: "Distinguish experimentally validated knowledge from unproven hypotheses.
Never promote a failed or merely proposed technique into a default.").

The ledger is `references/intelligence/ledger.jsonl`; one entry's shape is `references/intelligence/schema.json`, one
disposition's shape is `references/intelligence/disposition.schema.json`, and the rules are in
`references/intelligence/README.md`. This module reads them, lists every problem (`problems`) and returns the few
entries a later film needs (`query`). It changes nothing and calls nothing. It is not a contract, an authority or a
film's acceptance.

Fail closed (18 Dec 2026, findings WSG-01 to WSG-03 and the re-attack C742-01 to C742-03, WSG-B-01): every cited path
is checked in its normal form, spelled exactly as the directory listing spells each component, inside the repository;
every pointer must resolve; a default needs a typed disposition (`dispositions/PI-NNNN.json`, verdict ACCEPT_DEFAULT,
bound to the sha256 of the entry's claim, with accepted scope and hash-bound sources) whose file hash the entry
records; and `query` re-checks every flagged entry before it reports it as a default. Quoted words are never taken as
an acceptance: the absence of words of non-acceptance proves nothing, so they only add refusals. The machine checks
structure, binding and quotation; who wrote a disposition and whether it is right is not something a file can prove.

Pure functions; the only file reads are the ledger, the files it cites under the repository root, the dispositions
and the eav sources (to confirm that a cited `eav <command>` exists)."""
import hashlib
import json
import os
import re
import sys
import unicodedata
from pathlib import Path, PurePosixPath

KEYS = ("id", "kind", "stage", "profiles", "learned_on", "statement", "applies_when", "status", "default_eligible",
        "promotion", "candidate_evidence", "automation", "automation_ref", "evidence", "cheapest_adequate",
        "cost_note", "supersedes", "superseded_by", "notes")
OPTIONAL_KEYS = ("candidate_evidence",)   # may be left out; when present it stands in its place in KEYS
KINDS = ("technique", "failed_experiment", "creative_decision", "reference_evaluation", "defect_diagnosis",
         "quality_control", "recovery_method", "research_protocol", "compliance_procedure", "cost_measure",
         "coordination_rule")
STAGES = ("research", "script", "narration", "picture_render", "picture_generation", "composite", "diagram", "sound",
          "assembly", "review", "rights", "release", "operations", "spend")
# The six section profiles of references/section-profiles.json, and "all" for an entry that does not depend on them.
PROFILES = ("earth-flagship", "science-of-everything", "what-if", "forgotten-worlds", "stories-that-stay", "mythology")
STATUSES = ("validated", "failed", "proposed", "superseded")
AUTOMATION = ("none", "script", "eav_command", "contract_row", "skill_reference")
EVIDENCE_KINDS = ("independent_review", "acceptance", "measurement", "decision", "owner_words", "test",
                  "failed_attempt")
CHEAPEST = ("script", "cheap_model", "mid_model", "premium_model", "unknown")
EVIDENCE_KEYS = ("path", "kind", "pointer")

# An entry's promotion names its typed disposition and the sha256 of that file's bytes.
PROMOTION_KEYS = ("disposition", "sha256")
# A candidate: hash-bound material that may later support a disposition. It can never make a default by itself.
CANDIDATE_KEYS = ("record", "row_at", "row_kind", "row_sha256", "file_sha256", "verdict_quote", "scope")
# The typed disposition, one JSON file per entry (README, "Defaults").
DISPOSITION_SCHEMA = "eav.intelligence-disposition/1"
DISPOSITION_KEYS = ("schema", "entry_id", "claim_sha256", "verdict", "scope", "sources", "reviewer", "at")
VERDICTS = ("ACCEPT_DEFAULT", "HOLD", "REJECT")
ACCEPT = "ACCEPT_DEFAULT"   # the only verdict that can make a default
SCOPE_KEYS = ("applies_to", "excludes", "excludes_none_stated")
SOURCE_KEYS = ("record", "row_at", "row_kind", "row_sha256", "file_sha256", "quote")
REVIEWER_KEYS = ("role", "label", "independent_of_ledger_maker")
REVIEWER_ROLES = ("independent_reviewer", "person")
SKILL = "skills/earnalism-audiovisual"
DISPOSITIONS_DIR = f"{SKILL}/references/intelligence/dispositions"
AT_RE = re.compile(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}(?::\d{2})?Z\Z")

VALIDATING = ("independent_review", "acceptance", "measurement")   # what can make an entry validated
DEFAULTING = ("independent_review", "acceptance")                  # what a default's evidence must include
FAILING = ("failed_attempt", "independent_review", "measurement")  # what a failed entry must show
# The skill's own reference texts (lessons.md, this ledger, the dispositions and the like) retell a review; they are
# not the review. Compared casefolded and NFC-normalised, against the canonical skill and its mirror.
SKILL_TEXT_PREFIXES = (f"{SKILL}/references/", f".agents/{SKILL}/references/")
# Row kinds of a title's decisions.jsonl that may be a source: every row of each kind, read on 18 Dec 2026, is by its
# own text an independent reviewer's verdict (README, "Sources"). Mixed kinds (review, review_disposition, review_fix,
# second_host_admission, model_review, alternative_evaluation) and every maker, owner or root kind are out.
INDEPENDENT_ROW_KINDS = ("independent_review", "review_result", "reference_review", "attr_review_round11",
                         "attr_review_round12_pl7_1080", "attr_review_round12_pl7_4k", "attr_review_round13_photo",
                         "diagram_review_fix2", "diagram_review_fix3", "composite_review4", "composite_review5",
                         "shot24_finished_review", "shot24_rev2_review", "plates_4k_reviewed",
                         "r04_matched_review_and_method_change", "contract_review")
# Extra refusals over every quoted source: a quote whose sentence holds one of these (any case, as a word start) is
# refused. They only refuse; their absence accepts nothing.
DENY_WORDS = ("FIX NEEDED", "AFTER FIXES", "WITH CHANGES", "NOT accepted", "BELOW", "INSUFFICIENT", "FAIL", "HOLD",
              "sent back", "self-report", "provisional", "pending", "PARTLY", "PARTIAL", "NOT ASSESSED",
              "NOT judged", "conditional", "rejected", "not been validated", "unapproved", "no acceptance",
              "cannot recommend", "not recommend")
DENY_RE = re.compile(r"\b(?:" + "|".join(re.escape(w).replace(r"\ ", r"\s+") for w in DENY_WORDS) + ")",
                     re.IGNORECASE)
SENTENCE_END = re.compile(r"(?<=[.!?])\s+|\n")
SHA_RE = re.compile(r"[0-9a-f]{64}\Z")
MIN_QUOTE_WORDS = 3
COMPACT = ("id", "statement", "applies_when", "status", "default_eligible", "automation_ref", "scope", "provenance")
DEFAULT_LEDGER = Path(__file__).resolve().parents[2] / "references" / "intelligence" / "ledger.jsonl"
ID_RE = re.compile(r"PI-(\d{4,})\Z")
SLUG_RE = re.compile(r"[a-z0-9][a-z0-9-]*\Z")
MAX_SENTENCES = 2
NO_DEFAULT = "no default: no entry has a typed independent disposition"


def load(path) -> list:
    """The ledger's entries in file order. A line that is not a JSON object raises ValueError naming the line."""
    entries = []
    for n, line in enumerate(Path(path).read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        try:
            obj = json.loads(line)
        except json.JSONDecodeError as e:
            raise ValueError(f"line {n}: not JSON ({e.msg})") from None
        if not isinstance(obj, dict):
            raise ValueError(f"line {n}: not a JSON object")
        entries.append(obj)
    return entries


def claim_sha256(e) -> str:
    """sha256 of the entry's claim: its statement, a newline and its applies_when, UTF-8, exactly as in the ledger."""
    return hashlib.sha256(f"{e.get('statement')}\n{e.get('applies_when')}".encode("utf-8")).hexdigest()


def _sentences(text: str) -> int:
    return len([s for s in re.split(r"(?<=[.!?])\s+(?=[A-Z0-9'\"(])", text.strip()) if s])


def _text(e, key, where, out, sentences=None, nullable=False):
    v = e.get(key)
    if v is None and nullable:
        return
    if not isinstance(v, str) or not v.strip():
        out.append(f"{where}: {key} must be a non-empty string")
        return
    if sentences and _sentences(v) > sentences:
        out.append(f"{where}: {key} has more than {sentences} sentences")


def _fold(rel) -> str:
    return unicodedata.normalize("NFC", rel).casefold()


def is_skill_text(rel) -> bool:
    """True for the skill's own reference texts (canonical or mirror), in any case or Unicode form."""
    return _fold(rel).startswith(tuple(_fold(p) for p in SKILL_TEXT_PREFIXES))


class _Repo:
    """The repository the ledger cites, with each file and directory listing read once per check. `listdir` and
    `exists` may be injected to prove the spelling rule of a case-insensitive filesystem on any host."""

    def __init__(self, root, listdir=None, exists=None):
        self.root = Path(root)
        self.real = self.root.resolve()
        self._listdir = listdir or os.listdir
        self._exists = exists or (lambda p: p.exists())
        self._text, self._rows, self._listing, self._commands = {}, {}, {}, None

    def _spelled(self, parts) -> bool:
        """Every component spelled exactly as its directory's listing spells it."""
        d = self.root
        for x in parts:
            key = str(d)
            if key not in self._listing:
                try:
                    self._listing[key] = set(self._listdir(d))
                except OSError:
                    return False
            if x not in self._listing[key]:
                return False
            d = d / x
        return True

    def norm(self, ref):
        """(normalised POSIX path, None) for a repository-relative reference (`path` or `path#anchor`), or (None,
        reason). The reference must already be in its normal form: no `./`, `..`, absolute path, backslash, empty or
        doubled separator; each component spelled as the directory listing spells it (so a differently cased alias
        is refused even where the filesystem would accept it); no symlink anywhere on the way; and the resolved file
        must lie inside the repository."""
        if not isinstance(ref, str) or not ref.strip():
            return None, "is not a path"
        rel = ref.split("#", 1)[0]
        if not rel or "\\" in rel or rel.startswith("/") or re.match(r"[A-Za-z]:", rel):
            return None, "is not a repository-relative POSIX path"
        parts = rel.split("/")
        if any(x in ("", ".", "..") for x in parts) or str(PurePosixPath(rel)) != rel:
            return None, "is not in normal form (no ./, .., empty or doubled separator)"
        p = self.root.joinpath(*parts)
        if not self._exists(p):
            return None, "does not exist in the repository"
        if not self._spelled(parts):
            return None, "is not spelled as the directory listing spells it"
        q = self.root
        for x in parts:
            q = q / x
            if q.is_symlink():
                return None, "passes through a symlink"
        try:
            inside = p.resolve().relative_to(self.real).as_posix()
        except ValueError:
            return None, "resolves outside the repository"
        if inside != rel:
            return None, "resolves to another path"
        return rel, None

    def text(self, rel):
        if rel not in self._text:
            self._text[rel] = (self.root / rel).read_bytes()
        return self._text[rel]

    def rows(self, rel):
        """[(line bytes without the newline, parsed object or None)] of a .jsonl file."""
        if rel not in self._rows:
            out = []
            for line in self.text(rel).split(b"\n"):
                if not line.strip():
                    continue
                try:
                    obj = json.loads(line.decode("utf-8"))
                except (ValueError, UnicodeDecodeError):
                    obj = None
                out.append((line, obj if isinstance(obj, dict) else None))
            self._rows[rel] = out
        return self._rows[rel]

    def commands(self):
        if self._commands is None:
            folder = self.root / "skills" / "earnalism-audiovisual" / "software" / "eav"
            self._commands = "".join(p.read_text(encoding="utf-8") for p in sorted(folder.glob("*.py")))
        return self._commands


def _row_matches(rows, pointer):
    """The rows a jsonl pointer names: its exact `at`; or, where rows share an `at`, the exact `at` and the row's kind
    ("<at> <kind>"); or, where those are shared too, "<at> <kind> | <text>" with text found verbatim in the row's
    `what`. A pointer is sound only when exactly one row matches."""
    head, _, frag = pointer.partition(" | ")
    return [r for r in rows if r[1] is not None and isinstance(r[1].get("at"), str)
            and (head == r[1]["at"] or head == f"{r[1]['at']} {r[1].get('kind')}")
            and (not frag or frag in str(r[1].get("what")))]


def _sentence_around(text, start, end) -> str:
    """The sentence (or sentences) of `text` that hold text[start:end]: bounded by a full stop, question or
    exclamation mark followed by space, or by a line break."""
    lo = 0
    for m in SENTENCE_END.finditer(text, 0, start):
        lo = m.end()
    m = SENTENCE_END.search(text, end)
    return text[lo:m.start() if m else len(text)]


def _deny_words(text, quote) -> list:
    """Words of non-acceptance in the quote and in every sentence around each place it occurs."""
    found, at = set(), text.find(quote)
    while at != -1:
        found.update(m.group(0) for m in DENY_RE.finditer(_sentence_around(text, at, at + len(quote))))
        at = text.find(quote, at + 1)
    found.update(m.group(0) for m in DENY_RE.finditer(quote))
    return sorted(found)


def _evidence_problems(e, where, repo) -> list:
    out = []
    for i, item in enumerate(e.get("evidence") or []):
        if not isinstance(item, dict) or not isinstance(item.get("path"), str):
            continue
        rel, why = repo.norm(item["path"])
        if rel is None:
            out.append(f"{where}: evidence[{i}] path {item['path']} {why}")
            continue
        if "#" in item["path"]:
            out.append(f"{where}: evidence[{i}] path {item['path']} carries an anchor; put it in the pointer")
            continue
        ptr = item.get("pointer")
        if not isinstance(ptr, str) or not ptr.strip():
            continue
        if rel.endswith(".jsonl"):
            n = len(_row_matches(repo.rows(rel), ptr))
            if n != 1:
                out.append(f"{where}: evidence[{i}] pointer {ptr!r} names {n} rows of {rel} (it must name exactly "
                           f"one by its exact at, or at and kind)")
        elif ptr.encode("utf-8") not in repo.text(rel):
            out.append(f"{where}: evidence[{i}] pointer {ptr!r} does not occur verbatim in {rel}")
    return out


def _source_problems(src, keys, quote_key, e, where, repo) -> list:
    """One hash-bound source (a candidate, or a disposition's source): the record is a normalised primary record
    among the entry's evidence, its row or file hashes to the recorded sha256, a row's kind is an independent
    reviewer's, and the quote occurs verbatim and holds no word of non-acceptance in its sentence."""
    if not isinstance(src, dict) or list(src) != list(keys):
        return [f"{where} must have exactly the keys {', '.join(keys)}, in that order"]
    out = []
    for k in ("record", quote_key):
        if not isinstance(src[k], str) or not src[k].strip():
            out.append(f"{where} {k} must be a non-empty string")
    if out:
        return out
    if len(src[quote_key].split()) < MIN_QUOTE_WORDS:
        out.append(f"{where} {quote_key} must be at least {MIN_QUOTE_WORDS} words")
    rel, why = repo.norm(src["record"])
    if rel is None or "#" in src["record"]:
        return out + [f"{where} record {src['record']} {why or 'carries an anchor'}"]
    if is_skill_text(rel):
        return out + [f"{where} record {rel} is one of the skill's own texts, not a primary record"]
    if not any(isinstance(x, dict) and x.get("path") == rel for x in e.get("evidence") or []):
        out.append(f"{where} record {rel} is not among the entry's evidence")
    if rel.endswith(".jsonl"):
        if src["file_sha256"] is not None:
            out.append(f"{where} of a .jsonl row has file_sha256 null")
        if not all(isinstance(src[k], str) for k in ("row_at", "row_kind", "row_sha256")):
            return out + [f"{where} of a .jsonl row needs row_at, row_kind and row_sha256"]
        if not SHA_RE.match(src["row_sha256"]):
            return out + [f"{where} row_sha256 must be 64 lowercase hex digits"]
        if src["row_kind"] not in INDEPENDENT_ROW_KINDS:
            out.append(f"{where} row kind {src['row_kind']!r} is not an independent reviewer's kind")
        rows = [r for r in repo.rows(rel) if r[1] is not None and r[1].get("at") == src["row_at"]
                and r[1].get("kind") == src["row_kind"] and hashlib.sha256(r[0]).hexdigest() == src["row_sha256"]]
        if len(rows) != 1:
            return out + [f"{where} names no single row of {rel} with that at, kind and sha256 (the row was changed "
                          f"after binding, or never existed)"]
        text = rows[0][1].get("outcome")
        if not isinstance(text, str):
            return out + [f"{where}: the row has no outcome to quote"]
        place = "the row's outcome"
    else:
        if any(src[k] is not None for k in ("row_at", "row_kind", "row_sha256")):
            out.append(f"{where} of a file has row_at, row_kind and row_sha256 null")
        if not isinstance(src["file_sha256"], str) or not SHA_RE.match(src["file_sha256"]):
            return out + [f"{where} file_sha256 must be 64 lowercase hex digits"]
        data = repo.text(rel)
        if hashlib.sha256(data).hexdigest() != src["file_sha256"]:
            return out + [f"{where} record {rel} changed after binding (sha256 differs)"]
        try:
            text = data.decode("utf-8")
        except UnicodeDecodeError:
            return out + [f"{where} record {rel} is not UTF-8 text"]
        place = rel
    if src[quote_key] not in text:
        return out + [f"{where} {quote_key} does not occur verbatim in {place}"]
    denied = _deny_words(text, src[quote_key])
    if denied:
        out.append(f"{where} refused: the quoted sentence holds words of non-acceptance ({', '.join(denied)})")
    return out


def _candidate_problems(e, where, repo) -> list:
    if "candidate_evidence" not in e or e["candidate_evidence"] is None:
        return []
    c = e["candidate_evidence"]
    if not isinstance(c, list) or not c:
        return [f"{where}: candidate_evidence must be a non-empty list when present"]
    out = []
    for i, item in enumerate(c):
        w = f"{where}: candidate_evidence[{i}]"
        out += _source_problems(item, CANDIDATE_KEYS, "verdict_quote", e, w, repo)
        if isinstance(item, dict) and list(item) == list(CANDIDATE_KEYS):
            if not isinstance(item["scope"], str) or not item["scope"].strip():
                out.append(f"{w} scope must be a non-empty string")
            elif _sentences(item["scope"]) > 1:
                out.append(f"{w} scope must be one sentence")
    return out


def _disposition(e, where, repo):
    """(disposition, problems): the typed disposition the entry's promotion names, fully verified, or None."""
    pr = e.get("promotion")
    if pr is None:
        if e.get("default_eligible") is True:
            return None, [f"{where}: default_eligible needs a promotion naming a typed independent disposition"]
        return None, []
    if e.get("default_eligible") is not True:
        return None, [f"{where}: a promotion is only recorded on a default_eligible entry"]
    if not isinstance(pr, dict) or list(pr) != list(PROMOTION_KEYS):
        return None, [f"{where}: promotion must have exactly the keys {', '.join(PROMOTION_KEYS)}, in that order"]
    if not isinstance(pr["disposition"], str) or not isinstance(pr["sha256"], str) or not SHA_RE.match(pr["sha256"]):
        return None, [f"{where}: promotion needs a disposition path and its sha256 (64 lowercase hex digits)"]
    rel, why = repo.norm(pr["disposition"])
    if rel is None or "#" in pr["disposition"]:
        return None, [f"{where}: disposition {pr['disposition']} {why or 'carries an anchor'}"]
    expected = f"{DISPOSITIONS_DIR}/{e.get('id')}.json"
    if rel != expected:
        return None, [f"{where}: disposition {rel} is not {expected} (one file per entry in the dispositions folder)"]
    data = repo.text(rel)
    if hashlib.sha256(data).hexdigest() != pr["sha256"]:
        return None, [f"{where}: disposition {rel} changed after the promotion recorded it (sha256 differs)"]
    try:
        d = json.loads(data.decode("utf-8"))
    except (ValueError, UnicodeDecodeError):
        return None, [f"{where}: disposition {rel} is not a JSON object"]
    w = f"{where}: disposition"
    if not isinstance(d, dict) or list(d) != list(DISPOSITION_KEYS):
        return None, [f"{w} must have exactly the keys {', '.join(DISPOSITION_KEYS)}, in that order"]
    out = []
    if d["schema"] != DISPOSITION_SCHEMA:
        out.append(f"{w} schema must be {DISPOSITION_SCHEMA}")
    if d["entry_id"] != e.get("id"):
        out.append(f"{w} entry_id {d['entry_id']!r} is not {e.get('id')}")
    if d["claim_sha256"] != claim_sha256(e):
        out.append(f"{w} claim_sha256 does not match the entry's statement and applies_when (the claim changed after "
                   f"the disposition)")
    if d["verdict"] not in VERDICTS:
        out.append(f"{w} verdict {d['verdict']!r} is not one of {', '.join(VERDICTS)}")
    elif d["verdict"] != ACCEPT:
        out.append(f"{w} verdict is {d['verdict']}; only {ACCEPT} makes a default")
    sc = d["scope"]
    if not isinstance(sc, dict) or list(sc) != list(SCOPE_KEYS):
        out.append(f"{w} scope must have exactly the keys {', '.join(SCOPE_KEYS)}, in that order")
    else:
        if not (isinstance(sc["applies_to"], list) and sc["applies_to"]
                and all(isinstance(x, str) and x.strip() for x in sc["applies_to"])):
            out.append(f"{w} scope applies_to must be a non-empty list of non-empty strings")
        if not (isinstance(sc["excludes"], list) and all(isinstance(x, str) and x.strip() for x in sc["excludes"])):
            out.append(f"{w} scope excludes must be a list of non-empty strings")
        elif sc["excludes_none_stated"] is not (not sc["excludes"]):
            out.append(f"{w} scope excludes may be empty only with excludes_none_stated true (and is otherwise false)")
    src = d["sources"]
    if not isinstance(src, list) or not src:
        out.append(f"{w} sources must be a non-empty list")
    else:
        for i, s in enumerate(src):
            out += _source_problems(s, SOURCE_KEYS, "quote", e, f"{w} sources[{i}]", repo)
    rv = d["reviewer"]
    if not isinstance(rv, dict) or list(rv) != list(REVIEWER_KEYS):
        out.append(f"{w} reviewer must have exactly the keys {', '.join(REVIEWER_KEYS)}, in that order")
    else:
        if rv["role"] not in REVIEWER_ROLES:
            out.append(f"{w} reviewer role {rv['role']!r} is not one of {', '.join(REVIEWER_ROLES)}")
        if not isinstance(rv["label"], str) or not rv["label"].strip():
            out.append(f"{w} reviewer label must be a non-empty string")
        if rv["independent_of_ledger_maker"] is not True:
            out.append(f"{w} reviewer independent_of_ledger_maker must be true")
    if not isinstance(d["at"], str) or not AT_RE.match(d["at"]):
        out.append(f"{w} at must be a UTC time such as 2026-12-18T12:00Z")
    return (None if out else d), out


def _schema_problems(e, where) -> list:
    out = []
    expected = [k for k in KEYS if k in e or k not in OPTIONAL_KEYS]
    if list(e) != expected:
        missing = [k for k in KEYS if k not in e and k not in OPTIONAL_KEYS]
        extra = [k for k in e if k not in KEYS]
        if missing or extra:
            out.append(f"{where}: keys missing {missing} or unknown {extra}")
        else:
            out.append(f"{where}: keys are not in the order of the schema")
    for key, allowed in (("kind", KINDS), ("stage", STAGES), ("status", STATUSES), ("automation", AUTOMATION),
                         ("cheapest_adequate", CHEAPEST)):
        if e.get(key) not in allowed:
            out.append(f"{where}: {key} {e.get(key)!r} is not one of {', '.join(allowed)}")
    prof = e.get("profiles")
    if not isinstance(prof, list) or not prof:
        out.append(f"{where}: profiles must be a non-empty list")
    elif prof != ["all"] and ("all" in prof or any(p not in PROFILES for p in prof) or len(set(prof)) != len(prof)):
        out.append(f"{where}: profiles must be [\"all\"] or distinct names from {', '.join(PROFILES)}")
    titles = e.get("learned_on")
    if not isinstance(titles, list) or not titles or not all(isinstance(x, str) and SLUG_RE.match(x) for x in titles):
        out.append(f"{where}: learned_on must be a non-empty list of title slugs")
    _text(e, "statement", where, out, MAX_SENTENCES)
    _text(e, "applies_when", where, out, 1)
    _text(e, "cost_note", where, out, nullable=True)
    _text(e, "notes", where, out, MAX_SENTENCES, nullable=True)
    if not isinstance(e.get("default_eligible"), bool):
        out.append(f"{where}: default_eligible must be true or false")
    if e.get("promotion") is not None and not isinstance(e.get("promotion"), dict):
        out.append(f"{where}: promotion must be null or an object")
    ev = e.get("evidence")
    if not isinstance(ev, list) or not ev:
        out.append(f"{where}: evidence must be a non-empty list")
    else:
        for i, item in enumerate(ev):
            if not isinstance(item, dict) or sorted(item) != sorted(EVIDENCE_KEYS):
                out.append(f"{where}: evidence[{i}] must have exactly path, kind and pointer")
                continue
            if item["kind"] not in EVIDENCE_KINDS:
                out.append(f"{where}: evidence[{i}] kind {item['kind']!r} is not one of {', '.join(EVIDENCE_KINDS)}")
            for k in ("path", "pointer"):
                if not isinstance(item[k], str) or not item[k].strip():
                    out.append(f"{where}: evidence[{i}] {k} must be a non-empty string")
    for key in ("supersedes", "superseded_by"):
        v = e.get(key)
        if v is not None and not (isinstance(v, str) and ID_RE.match(v)):
            out.append(f"{where}: {key} must be an entry id or null")
    return out


def _rule_problems(e, where) -> list:
    """The status, default, automation and cheapest-level rules of the README."""
    out = []
    status, ev = e.get("status"), [x for x in e.get("evidence") or [] if isinstance(x, dict)]
    kinds = {x.get("kind") for x in ev}
    if status == "validated" and not kinds & set(VALIDATING):
        out.append(f"{where}: validated needs evidence of kind independent_review, acceptance or measurement")
    if status == "failed" and not kinds & set(FAILING):
        out.append(f"{where}: failed needs evidence of kind failed_attempt, independent_review or measurement")
    if status == "superseded" and not e.get("superseded_by"):
        out.append(f"{where}: a superseded entry must name superseded_by")
    if e.get("default_eligible") is True:
        if status != "validated":
            out.append(f"{where}: a {status} entry is never default_eligible")
        elif not kinds & set(DEFAULTING):
            out.append(f"{where}: default_eligible needs evidence of kind independent_review or acceptance")
        elif not any(x.get("kind") in DEFAULTING and not is_skill_text(str(x.get("path", ""))) for x in ev):
            out.append(f"{where}: default_eligible needs independent evidence from a primary record, "
                       f"not only from the skill's reference texts")
    auto, ref = e.get("automation"), e.get("automation_ref")
    if auto == "none" and ref is not None:
        out.append(f"{where}: automation none must have automation_ref null")
    if auto not in (None, "none") and (not isinstance(ref, str) or not ref.strip()):
        out.append(f"{where}: automation {auto} needs automation_ref")
    if e.get("cheapest_adequate") not in (None, "unknown") and not kinds & set(VALIDATING):
        out.append(f"{where}: cheapest_adequate other than unknown needs evidence of work done and accepted")
    return out


def _automation_problems(e, where, repo) -> list:
    auto, ref = e.get("automation"), e.get("automation_ref")
    if isinstance(ref, str) and auto in ("script", "contract_row", "skill_reference"):
        rel, why = repo.norm(ref)
        if rel is None:
            return [f"{where}: automation_ref {ref} {why}"]
    elif isinstance(ref, str) and auto == "eav_command":
        words = ref.split()
        if len(words) < 2 or words[0] != "eav":
            return [f"{where}: an eav_command automation_ref must read 'eav <command> ...'"]
        if f'"{words[1]}"' not in repo.commands():
            return [f"{where}: automation_ref names an eav command that does not exist: {words[1]}"]
    return []


def _entry_check(e, where, repo):
    """(verified disposition or None, every problem of one entry on its own)."""
    if not isinstance(e, dict):
        return None, [f"{where or 'entry'}: not an object"]
    where = where or f"entry {e.get('id', '?')}"
    out = [] if isinstance(e.get("id"), str) and ID_RE.match(e["id"]) else [f"{where}: id must look like PI-0001"]
    out += _schema_problems(e, where)
    out += _rule_problems(e, where)
    out += _evidence_problems(e, where, repo)
    out += _automation_problems(e, where, repo)
    out += _candidate_problems(e, where, repo)
    d, found = _disposition(e, where, repo)
    out += found
    return (d if not out else None), out


def entry_problems(e, repo_root, where=None, _repo=None) -> list:
    """Every problem of one entry on its own (all rules but the id order and the supersede links, which need the whole
    ledger), checked against the repository: evidence paths and pointers, automation, candidates and the disposition."""
    return _entry_check(e, where, _repo or _Repo(repo_root))[1]


def problems(entries, repo_root, _repo=None) -> list:
    """Every problem of the ledger as a sentence; an empty list means the ledger is sound."""
    repo = _repo or _Repo(repo_root)
    out, ids, last = [], {}, -1
    for n, e in enumerate(entries, 1):
        where = f"entry {n} ({e.get('id', '?')})" if isinstance(e, dict) else f"entry {n}"
        if not isinstance(e, dict):
            out.append(f"{where}: not an object")
            continue
        m = ID_RE.match(e["id"]) if isinstance(e.get("id"), str) else None
        if m:
            num = int(m.group(1))
            if e["id"] in ids:
                out.append(f"{where}: id {e['id']} is used again (ids are never reused)")
            elif num <= last:
                out.append(f"{where}: id {e['id']} is not above the one before it (ids only go up)")
            ids[e["id"]] = e
            last = max(last, num)
        out += entry_problems(e, repo.root, where, repo)
    for e in entries:
        if not isinstance(e, dict):
            continue
        for key, back in (("supersedes", "superseded_by"), ("superseded_by", "supersedes")):
            target = e.get(key)
            if not isinstance(target, str):
                continue
            other = ids.get(target)
            if other is None:
                out.append(f"{e.get('id')}: {key} names {target}, which is not in the ledger")
            elif target == e.get("id"):
                out.append(f"{e.get('id')}: {key} names itself")
            elif other.get(back) != e.get("id"):
                out.append(f"{e.get('id')}: {key} {target} is not mutual ({target}.{back} is {other.get(back)!r})")
    return out


MODULE_REPO = Path(__file__).resolve().parents[4]


def _record(e, d) -> dict:
    """The compact record of an entry: its default_eligible is the verified answer, and a default carries its accepted
    scope and its provenance (disposition path and sha256, each source's record and hash)."""
    rec = {k: e.get(k) for k in ("id", "statement", "applies_when", "status")}
    rec["default_eligible"] = d is not None
    rec["automation_ref"] = e.get("automation_ref")
    rec["scope"] = None if d is None else {"applies_to": d["scope"]["applies_to"], "excludes": d["scope"]["excludes"]}
    rec["provenance"] = None if d is None else {
        "disposition": e["promotion"]["disposition"], "sha256": e["promotion"]["sha256"],
        "sources": [{"record": s["record"], "row_at": s["row_at"], "sha256": s["row_sha256"] or s["file_sha256"]}
                    for s in d["sources"]]}
    return rec


def defaults(entries, repo_root=None, _repo=None) -> list:
    """The ids of the entries that are defaults: validated, flagged, and with a verified ACCEPT_DEFAULT disposition."""
    repo = _repo or _Repo(repo_root if repo_root is not None else MODULE_REPO)
    return [e["id"] for e in entries if isinstance(e, dict) and e.get("default_eligible") is True
            and e.get("status") == "validated" and _entry_check(e, None, repo)[0] is not None]


def query(entries, stage=None, profile=None, status=None, defaults_only=False, repo_root=None, _repo=None) -> list:
    """Compact records of the entries that match: a stage, a profile (an entry for "all" matches every profile), one
    status or a list of them. A superseded entry is returned only when its status is asked for by name.

    Fail closed: an entry flagged default_eligible is re-checked now against the repository at `repo_root` (default:
    this module's repository), its disposition included; it is reported as a default, with its accepted scope and
    provenance, only if it is validated and has no problem. With `defaults_only` only such entries are returned. The
    flag alone never makes a default."""
    want = None if status is None else ({status} if isinstance(status, str) else set(status))
    repo = None
    out = []
    for e in entries:
        if not isinstance(e, dict):
            continue
        if stage is not None and e.get("stage") != stage:
            continue
        prof = e.get("profiles") if isinstance(e.get("profiles"), list) else []
        if profile is not None and profile != "all" and "all" not in prof and profile not in prof:
            continue
        if want is not None and e.get("status") not in want:
            continue
        if want is None and e.get("status") == "superseded":
            continue
        d = None
        if e.get("default_eligible") is True and e.get("status") == "validated":
            repo = repo or _repo or _Repo(repo_root if repo_root is not None else MODULE_REPO)
            d = _entry_check(e, None, repo)[0]
        if defaults_only and d is None:
            continue
        out.append(_record(e, d))
    return out


def _repo_root(ledger: Path) -> Path:
    for parent in ledger.resolve().parents:
        if (parent / "skills" / "earnalism-audiovisual").is_dir():
            return parent
    return MODULE_REPO   # a ledger outside a checkout is read against this module's repository


def cmd_check(args) -> int:
    """`eav intelligence-check [--ledger PATH]`: exit 0 when the ledger is sound, 1 with every problem."""
    ledger = Path(args.ledger) if args.ledger else DEFAULT_LEDGER
    entries = load(ledger)
    found = problems(entries, _repo_root(ledger))
    if found:
        print(f"intelligence-check: {len(found)} problem(s) in {ledger}")
        for p in found:
            print(f"  - {p}")
        return 1
    print(f"intelligence-check: {len(entries)} entries, no problem")
    return 0


def cmd_query(args) -> int:
    """`eav intelligence-query --stage S [--profile P] [--defaults-only] [--status ...] [--ledger PATH]`: the whole
    ledger is checked first; with any problem the problems go to stderr, nothing is printed and the exit is 1.
    Otherwise one compact JSON line per matching entry. With --defaults-only and no default, one line on stderr says
    why, and the exit is 0."""
    ledger = Path(getattr(args, "ledger", None) or DEFAULT_LEDGER)
    root = _repo_root(ledger)
    try:
        entries = load(ledger)
    except (OSError, ValueError) as e:
        print(f"intelligence-query: cannot read {ledger}: {e}", file=sys.stderr)
        return 1
    repo = _Repo(root)
    found = problems(entries, root, repo)
    if found:
        print(f"intelligence-query: refused, {len(found)} problem(s) in {ledger}", file=sys.stderr)
        for p in found:
            print(f"  - {p}", file=sys.stderr)
        return 1
    recs = query(entries, stage=args.stage, profile=args.profile, status=args.status or None,
                 defaults_only=args.defaults_only, _repo=repo)
    for rec in recs:
        print(json.dumps(rec, ensure_ascii=False))
    if args.defaults_only and not recs:
        print(NO_DEFAULT if not defaults(entries, _repo=repo) else "no default matches this query", file=sys.stderr)
    return 0
