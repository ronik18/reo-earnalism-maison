"""The production-intelligence ledger: what the programme has learned, one short entry per idea, with its status and
evidence (owner, 18 Dec 2026, section O: "Distinguish experimentally validated knowledge from unproven hypotheses.
Never promote a failed or merely proposed technique into a default.").

The ledger is `references/intelligence/ledger.jsonl`; one entry's shape is `references/intelligence/schema.json` and
the rules are in `references/intelligence/README.md`. This module reads it, lists every problem (`problems`) and
returns the few entries a later film needs (`query`). It changes nothing and calls nothing. It is not a contract, an
authority or a film's acceptance.

Pure functions; the only file reads are the ledger itself and, for `problems`, the existence of the paths it cites
under the repository root (and the eav sources, to confirm that a cited `eav <command>` exists)."""
import json
import re
from pathlib import Path

KEYS = ("id", "kind", "stage", "profiles", "learned_on", "statement", "applies_when", "status", "default_eligible",
        "automation", "automation_ref", "evidence", "cheapest_adequate", "cost_note", "supersedes", "superseded_by",
        "notes")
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

VALIDATING = ("independent_review", "acceptance", "measurement")   # what can make an entry validated
DEFAULTING = ("independent_review", "acceptance")                  # what can make a validated entry a default
SKILL_TEXT_PREFIX = "skills/earnalism-audiovisual/references/"
FAILING = ("failed_attempt", "independent_review", "measurement")  # what a failed entry must show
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


def _repo_path(root: Path, ref: str):
    """The file a repository-relative reference names (`path` or `path#anchor`), or None when it is not one."""
    rel = ref.split("#", 1)[0]
    if not rel or rel.startswith("/") or ".." in Path(rel).parts:
        return None
    return root / rel


def _eav_commands(root: Path) -> str:
    folder = root / "skills" / "earnalism-audiovisual" / "software" / "eav"
    return "".join(p.read_text(encoding="utf-8") for p in sorted(folder.glob("*.py")))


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
        elif not any(x.get("kind") in DEFAULTING and not str(x.get("path", "")).startswith(SKILL_TEXT_PREFIX)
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


def problems(entries, repo_root) -> list:
    """Every problem of the ledger as a sentence; an empty list means the ledger is sound."""
    root = Path(repo_root)
    out, ids, last = [], {}, -1
    commands = None
    for n, e in enumerate(entries, 1):
        where = f"entry {n} ({e.get('id', '?')})" if isinstance(e, dict) else f"entry {n}"
        if not isinstance(e, dict):
            out.append(f"{where}: not an object")
            continue
        m = ID_RE.match(e.get("id") or "") if isinstance(e.get("id"), str) else None
        if not m:
            out.append(f"{where}: id must look like PI-0001")
        else:
            num = int(m.group(1))
            if e["id"] in ids:
                out.append(f"{where}: id {e['id']} is used again (ids are never reused)")
            elif num <= last:
                out.append(f"{where}: id {e['id']} is not above the one before it (ids only go up)")
            ids[e["id"]] = e
            last = max(last, num)
        out += _schema_problems(e, where)
        out += _rule_problems(e, where)
        for i, item in enumerate(e.get("evidence") or []):
            if isinstance(item, dict) and isinstance(item.get("path"), str):
                p = _repo_path(root, item["path"])
                if p is None or not p.exists():
                    out.append(f"{where}: evidence[{i}] path {item['path']} does not exist in the repository")
        auto, ref = e.get("automation"), e.get("automation_ref")
        if isinstance(ref, str) and auto in ("script", "contract_row", "skill_reference"):
            p = _repo_path(root, ref)
            if p is None or not p.exists():
                out.append(f"{where}: automation_ref {ref} does not exist in the repository")
        elif isinstance(ref, str) and auto == "eav_command":
            words = ref.split()
            if len(words) < 2 or words[0] != "eav":
                out.append(f"{where}: an eav_command automation_ref must read 'eav <command> ...'")
            else:
                if commands is None:
                    commands = _eav_commands(root)
                if f'"{words[1]}"' not in commands:
                    out.append(f"{where}: automation_ref names an eav command that does not exist: {words[1]}")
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


def query(entries, stage=None, profile=None, status=None, defaults_only=False) -> list:
    """Compact records of the entries that match: a stage, a profile (an entry for "all" matches every profile), one
    status or a list of them, and with `defaults_only` only default-eligible entries. A superseded entry is returned
    only when its status is asked for by name."""
    want = None if status is None else ({status} if isinstance(status, str) else set(status))
    out = []
    for e in entries:
        if stage is not None and e.get("stage") != stage:
            continue
        if profile is not None and profile != "all" and "all" not in e.get("profiles", []) \
                and profile not in e.get("profiles", []):
            continue
        if want is not None and e.get("status") not in want:
            continue
        if want is None and e.get("status") == "superseded":
            continue
        if defaults_only and e.get("default_eligible") is not True:
            continue
        out.append({k: e.get(k) for k in COMPACT})
    return out


def _repo_root(ledger: Path) -> Path:
    for parent in ledger.resolve().parents:
        if (parent / "skills" / "earnalism-audiovisual").is_dir():
            return parent
    return Path(__file__).resolve().parents[4]   # a ledger outside a checkout is read against this module's repository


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
    """`eav intelligence-query --stage S [--profile P] [--defaults-only] [--status ...]`: one compact JSON line per
    matching entry."""
    ledger = Path(getattr(args, "ledger", None) or DEFAULT_LEDGER)
    for rec in query(load(ledger), stage=args.stage, profile=args.profile, status=args.status or None,
                     defaults_only=args.defaults_only):
        print(json.dumps(rec, ensure_ascii=False))
    return 0
