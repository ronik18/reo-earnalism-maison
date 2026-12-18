"""The production-intelligence ledger: what the programme has learned, one short entry per idea, with its status and
evidence (owner, 18 Dec 2026, section O: "Distinguish experimentally validated knowledge from unproven hypotheses.
Never promote a failed or merely proposed technique into a default.").

The ledger is `references/intelligence/ledger.jsonl`; one entry's shape is `references/intelligence/schema.json` and
the rules are in `references/intelligence/README.md`. This module reads it, lists every problem (`problems`) and
returns the few entries a later film needs (`query`). It changes nothing and calls nothing. It is not a contract, an
authority or a film's acceptance.

Fail closed (18 Dec 2026, findings WSG-01 to WSG-03): every cited path is checked in its normal form inside the
repository; every pointer must resolve (a .jsonl row by its exact `at`, else a verbatim string of the file); a default
needs a promotion bound by sha256 to one independent reviewer's row or file, with a verbatim verdict quote free of
words of non-acceptance; and `query(defaults_only=True)` re-checks each entry before returning it. The machine checks
structure, binding and quotation; whether the quote covers the claim is an independent reader's judgement.

Pure functions; the only file reads are the ledger, the files it cites under the repository root, and the eav sources
(to confirm that a cited `eav <command>` exists)."""
import hashlib
import json
import re
import sys
from pathlib import Path, PurePosixPath

KEYS = ("id", "kind", "stage", "profiles", "learned_on", "statement", "applies_when", "status", "default_eligible",
        "promotion", "automation", "automation_ref", "evidence", "cheapest_adequate", "cost_note", "supersedes",
        "superseded_by", "notes")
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
PROMOTION_KEYS = ("record", "row_at", "row_kind", "row_sha256", "file_sha256", "verdict_quote", "scope")

VALIDATING = ("independent_review", "acceptance", "measurement")   # what can make an entry validated
DEFAULTING = ("independent_review", "acceptance")                  # what a default's evidence must include
FAILING = ("failed_attempt", "independent_review", "measurement")  # what a failed entry must show
# The skill's own reference texts (lessons.md, this ledger and the like) retell a review; they are not the review.
SKILL_TEXT_PREFIXES = ("skills/earnalism-audiovisual/references/", ".agents/skills/earnalism-audiovisual/references/")
SKILL_TEXT_PREFIX = SKILL_TEXT_PREFIXES[0]
# Row kinds of a title's decisions.jsonl that may carry a promotion: every row of each kind, read on 18 Dec 2026, is by
# its own text an independent reviewer's verdict (README, "Promotion"). Mixed kinds (review, review_disposition,
# review_fix, second_host_admission, model_review, alternative_evaluation) and every maker, owner or root kind are out.
INDEPENDENT_ROW_KINDS = ("independent_review", "review_result", "reference_review", "attr_review_round11",
                         "attr_review_round12_pl7_1080", "attr_review_round12_pl7_4k", "attr_review_round13_photo",
                         "diagram_review_fix2", "diagram_review_fix3", "composite_review4", "composite_review5",
                         "shot24_finished_review", "shot24_rev2_review", "plates_4k_reviewed",
                         "r04_matched_review_and_method_change", "contract_review")
# Words of non-acceptance: a promotion whose quoted sentence holds one (any case, as a word start) is refused.
DENY_WORDS = ("FIX NEEDED", "AFTER FIXES", "WITH CHANGES", "NOT accepted", "BELOW", "INSUFFICIENT", "FAIL", "HOLD",
              "sent back", "self-report", "provisional", "pending", "PARTLY", "PARTIAL", "NOT ASSESSED",
              "NOT judged", "conditional")
DENY_RE = re.compile(r"\b(?:" + "|".join(re.escape(w).replace(r"\ ", r"\s+") for w in DENY_WORDS) + ")",
                     re.IGNORECASE)
SENTENCE_END = re.compile(r"(?<=[.!?])\s+|\n")
SHA_RE = re.compile(r"[0-9a-f]{64}\Z")
MIN_QUOTE_WORDS = 3
COMPACT = ("id", "statement", "applies_when", "status", "automation_ref")
DEFAULT_LEDGER = Path(__file__).resolve().parents[2] / "references" / "intelligence" / "ledger.jsonl"
ID_RE = re.compile(r"PI-(\d{4,})\Z")
SLUG_RE = re.compile(r"[a-z0-9][a-z0-9-]*\Z")
MAX_SENTENCES = 2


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


class _Repo:
    """The repository the ledger cites, with each file read once per check."""

    def __init__(self, root):
        self.root = Path(root)
        self.real = self.root.resolve()
        self._text, self._rows, self._commands = {}, {}, None

    def norm(self, ref):
        """(normalised POSIX path, None) for a repository-relative reference (`path` or `path#anchor`), or (None,
        reason). The reference must already be in its normal form: no `./`, `..`, absolute path, backslash, empty or
        doubled separator, and no symlink anywhere on the way; the resolved file must lie inside the repository."""
        if not isinstance(ref, str) or not ref.strip():
            return None, "is not a path"
        rel = ref.split("#", 1)[0]
        if not rel or "\\" in rel or rel.startswith("/") or re.match(r"[A-Za-z]:", rel):
            return None, "is not a repository-relative POSIX path"
        parts = rel.split("/")
        if any(x in ("", ".", "..") for x in parts) or str(PurePosixPath(rel)) != rel:
            return None, "is not in normal form (no ./, .., empty or doubled separator)"
        p = self.root.joinpath(*parts)
        if not p.exists():
            return None, "does not exist in the repository"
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


def _promotion_problems(e, where, repo) -> list:
    """The binding of a default to an independent reviewer's acceptance (README, "Promotion")."""
    pr, out = e.get("promotion"), []
    if pr is None:
        if e.get("default_eligible") is True:
            out.append(f"{where}: default_eligible needs a promotion bound to an independent acceptance")
        return out
    if e.get("default_eligible") is not True:
        return [f"{where}: a promotion is only recorded on a default_eligible entry"]
    if not isinstance(pr, dict) or list(pr) != list(PROMOTION_KEYS):
        return [f"{where}: promotion must have exactly the keys {', '.join(PROMOTION_KEYS)}, in that order"]
    for k in ("record", "verdict_quote", "scope"):
        if not isinstance(pr[k], str) or not pr[k].strip():
            out.append(f"{where}: promotion {k} must be a non-empty string")
    if out:
        return out
    if _sentences(pr["scope"]) > 1:
        out.append(f"{where}: promotion scope must be one sentence")
    if len(pr["verdict_quote"].split()) < MIN_QUOTE_WORDS:
        out.append(f"{where}: promotion verdict_quote must be at least {MIN_QUOTE_WORDS} words")
    rel, why = repo.norm(pr["record"])
    if rel is None or "#" in pr["record"]:
        return out + [f"{where}: promotion record {pr['record']} {why or 'carries an anchor'}"]
    if rel.startswith(SKILL_TEXT_PREFIXES):
        return out + [f"{where}: promotion record {rel} is one of the skill's own texts, not a primary record"]
    if not any(isinstance(x, dict) and x.get("path") == rel for x in e.get("evidence") or []):
        out.append(f"{where}: promotion record {rel} is not among the entry's evidence")
    if rel.endswith(".jsonl"):
        if pr["file_sha256"] is not None:
            out.append(f"{where}: promotion of a .jsonl row has file_sha256 null")
        if not all(isinstance(pr[k], str) for k in ("row_at", "row_kind", "row_sha256")):
            return out + [f"{where}: promotion of a .jsonl row needs row_at, row_kind and row_sha256"]
        if not SHA_RE.match(pr["row_sha256"]):
            return out + [f"{where}: promotion row_sha256 must be 64 lowercase hex digits"]
        if pr["row_kind"] not in INDEPENDENT_ROW_KINDS:
            out.append(f"{where}: promotion row kind {pr['row_kind']!r} is not an independent reviewer's kind")
        rows = [r for r in repo.rows(rel) if r[1] is not None and r[1].get("at") == pr["row_at"]
                and r[1].get("kind") == pr["row_kind"] and hashlib.sha256(r[0]).hexdigest() == pr["row_sha256"]]
        if len(rows) != 1:
            return out + [f"{where}: promotion names no single row of {rel} with that at, kind and sha256 (the row "
                          f"was changed after binding, or never existed)"]
        text = rows[0][1].get("outcome")
        if not isinstance(text, str):
            return out + [f"{where}: the promotion's row has no outcome to quote"]
        place = "the row's outcome"
    else:
        if any(pr[k] is not None for k in ("row_at", "row_kind", "row_sha256")):
            out.append(f"{where}: promotion of a file has row_at, row_kind and row_sha256 null")
        if not isinstance(pr["file_sha256"], str) or not SHA_RE.match(pr["file_sha256"]):
            return out + [f"{where}: promotion file_sha256 must be 64 lowercase hex digits"]
        data = repo.text(rel)
        if hashlib.sha256(data).hexdigest() != pr["file_sha256"]:
            return out + [f"{where}: promotion record {rel} changed after binding (sha256 differs)"]
        try:
            text = data.decode("utf-8")
        except UnicodeDecodeError:
            return out + [f"{where}: promotion record {rel} is not UTF-8 text"]
        place = rel
    if pr["verdict_quote"] not in text:
        return out + [f"{where}: promotion verdict_quote does not occur verbatim in {place}"]
    denied = _deny_words(text, pr["verdict_quote"])
    if denied:
        out.append(f"{where}: promotion refused: the quoted sentence holds words of non-acceptance "
                   f"({', '.join(denied)})")
    return out


def _schema_problems(e, where) -> list:
    out = []
    if list(e) != list(KEYS):
        missing = [k for k in KEYS if k not in e]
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
        elif not any(x.get("kind") in DEFAULTING and not str(x.get("path", "")).startswith(SKILL_TEXT_PREFIXES)
                     for x in ev):
            # The skill's own reference texts (lessons.md and the like) retell a review; they are not the review.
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


def entry_problems(e, repo_root, where=None, _repo=None) -> list:
    """Every problem of one entry on its own (all rules but the id order and the supersede links, which need the whole
    ledger), checked against the repository: evidence paths and pointers, automation and the promotion."""
    if not isinstance(e, dict):
        return [f"{where or 'entry'}: not an object"]
    where = where or f"entry {e.get('id', '?')}"
    repo = _repo or _Repo(repo_root)
    if not isinstance(e.get("id"), str) or not ID_RE.match(e["id"]):
        out = [f"{where}: id must look like PI-0001"]
    else:
        out = []
    out += _schema_problems(e, where)
    out += _rule_problems(e, where)
    out += _evidence_problems(e, where, repo)
    out += _automation_problems(e, where, repo)
    out += _promotion_problems(e, where, repo)
    return out


def problems(entries, repo_root) -> list:
    """Every problem of the ledger as a sentence; an empty list means the ledger is sound."""
    repo = _Repo(repo_root)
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


def query(entries, stage=None, profile=None, status=None, defaults_only=False, repo_root=None) -> list:
    """Compact records of the entries that match: a stage, a profile (an entry for "all" matches every profile), one
    status or a list of them. A superseded entry is returned only when its status is asked for by name.

    With `defaults_only` the retrieval fails closed: an entry is returned only if its status is validated, its
    default_eligible is true AND its own problems, promotion included, checked now against the repository at
    `repo_root` (default: this module's repository), are none. The flag alone never makes a default."""
    want = None if status is None else ({status} if isinstance(status, str) else set(status))
    repo = _Repo(repo_root if repo_root is not None else MODULE_REPO) if defaults_only else None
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
        if defaults_only and not (e.get("status") == "validated" and e.get("default_eligible") is True
                                  and not entry_problems(e, repo.root, None, repo)):
            continue
        out.append({k: e.get(k) for k in COMPACT})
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
    Otherwise one compact JSON line per matching entry."""
    ledger = Path(getattr(args, "ledger", None) or DEFAULT_LEDGER)
    root = _repo_root(ledger)
    try:
        entries = load(ledger)
    except (OSError, ValueError) as e:
        print(f"intelligence-query: cannot read {ledger}: {e}", file=sys.stderr)
        return 1
    found = problems(entries, root)
    if found:
        print(f"intelligence-query: refused, {len(found)} problem(s) in {ledger}", file=sys.stderr)
        for p in found:
            print(f"  - {p}", file=sys.stderr)
        return 1
    for rec in query(entries, stage=args.stage, profile=args.profile, status=args.status or None,
                     defaults_only=args.defaults_only, repo_root=root):
        print(json.dumps(rec, ensure_ascii=False))
    return 0
