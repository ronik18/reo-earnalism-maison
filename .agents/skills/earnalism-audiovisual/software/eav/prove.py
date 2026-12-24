"""PROVE and MEASURE: the production acceptance protocol (references/prove.md).

PROVE decides whether one version of a title's film is accepted against a contract that was written and frozen before
the film was judged. MEASURE records what was observed after publication against hypotheses written before it. Every
file lives under `<title root>/prove/`:

  contract-v<N>.json   the acceptance contract (schema eav.prove-contract/1). A draft until `freeze` writes its
                       "frozen" block with the sha256 of the rest of the document; after that it is not edited and
                       it is not frozen a second time. A change is a new version (`new_version`), and a new version
                       that changes an existing standard is frozen only with the owner's own words, which are
                       recorded beside the list of what was changed.
  versions.json        the film versions v1, v2, ... in order, each with its sha256 and the sha256 of the contract
                       it was registered under; an entry is never changed.
  tests.jsonl          the test ledger, one row per line.
  defects.jsonl        the defect ledger.
  scores.jsonl         the reviewer scorecards.
  gates.jsonl          the gate records.
  measure-plan.json    the hypotheses, the fixed windows and the metric names, written once.
  measure.jsonl        the observations after publication.

The .jsonl ledgers are append-only: a correction is a new row and the latest row for the same key wins. Nothing here
rewrites a row, calls a network or a GPU, or spends anything. A function that writes takes `now` (default: the current
UTC time) so a test can fix the time. A refusal raises `Refused` with the reason.

The verdict of `verdict` is about one film against one contract. It says nothing about how an audience will respond:
`measure_verdict` reports observed numbers only and never calls them a result of the production decisions.
"""
import difflib
import hashlib
import json
import re
import unicodedata
from datetime import datetime, timezone
from fractions import Fraction
from pathlib import Path

from . import indreview, sections

CONTRACT_SCHEMA = "eav.prove-contract/1"
VERSIONS_SCHEMA = "eav.prove-versions/1"
TRACE_SCHEMA = "eav.prove-traceability/1"
MEASURE_SCHEMA = "eav.measure-plan/1"

AREAS = ("audience", "story", "fact", "visual", "consistency", "animation", "narration", "sound", "captions",
         "accessibility", "platform", "rights", "integrity", "resilience", "cost")
# Areas that only a section profile's reference requirements use (eav/sections.py); a contract may name them too.
SECTION_AREAS = ("reference",)
KINDS = ("objective", "subjective", "hypothesis")

# (id, name, weight); the weights sum to 100.
DEFAULT_DIMENSIONS = (
    ("story", "Storytelling and emotional engagement", 15),
    ("hook", "Hook and attention", 15),
    ("visual", "Visual and cinematic quality", 15),
    ("fact", "Factual and source accuracy", 15),
    ("audio", "Audio, voice and sound design", 10),
    ("animation", "Animation and temporal continuity", 10),
    ("originality", "Originality", 5),
    ("accessibility", "Accessibility and clarity", 5),
    ("platform", "Platform suitability", 5),
    ("ending", "Ending and narrative satisfaction", 5),
)
# An uncalibrated starting value: no set of films has been scored against it yet. It is not a predictor of audience
# performance, and a film that reaches it has only met this contract.
DEFAULT_THRESHOLD = 90
# (id, name, owner_only)
DEFAULT_GATES = (
    ("fact", "Factual and source verification", False),
    ("rights", "Copyright and commercial-use compliance", False),
    ("pixels", "Pixel preservation and freeze guarantees", False),
    ("defects", "No open critical audiovisual defect", False),
    ("inspected", "Complete rendered master inspected", False),
    ("regression", "Required regression and GPU tests passed", False),
    ("human", "Owner's publish decision", True),   # the one step left to a person (owner, 24 December 2026, CB)
)
# The gate name of contracts frozen before 24 December 2026 that asked for a person to watch. CC: it is met by an
# independent review of the very master (subject film_master), recorded as itself and never as the owner.
PERSON_VIEWING_GATE = "Human viewer acceptance"
BUDGET_KEYS = ("iterations_max", "colab_cu_max", "modal_usd_max", "hosted_credits_max", "wall_hours_max")
# A version's recorded spend, and the budget figure each key is held against.
SPEND_KEYS = {"iterations": "iterations_max", "colab_cu": "colab_cu_max", "modal_usd": "modal_usd_max",
              "hosted_credits": "hosted_credits_max", "wall_hours": "wall_hours_max"}
CONTRACT_KEYS = ("schema", "version", "title", "production_prompt", "audience", "promise", "journey", "requirements",
                 "rejection_criteria", "scenes", "scorecard", "gates", "budget", "notes", "supersedes", "frozen",
                 "section", "section_profiles", "open_holds", "holds")
# What prove-freeze will not freeze (freeze() only; a frozen contract is read as it is). A budget whose spending
# ceilings are all zero: iterations_max is a count that validation already holds at 1 or more, so it does not count as
# a ceiling; colab_cu_max, modal_usd_max, hosted_credits_max and wall_hours_max do. And a draft that lists open holds
# in its top-level "open_holds" or "holds" (a list of strings; an empty list is none).
SPENDING_CEILINGS = tuple(k for k in BUDGET_KEYS if k != "iterations_max")
HOLD_KEYS = ("open_holds", "holds")
REQUIREMENT_KEYS = ("id", "area", "text", "kind", "mandatory", "threshold", "procedure", "approved_deviations",
                    "comparison", "attributes", "framing", "authority")
# What a new contract version may not change in a requirement that stays mandatory without the owner's words.
REQUIREMENT_TERMS = ("area", "kind", "text", "threshold", "procedure", "comparison", "attributes", "framing")
# The ledgers a row reaches only under a frozen contract: a row in one of them shows that a contract was frozen.
LEDGERS_UNDER_A_CONTRACT = ("tests.jsonl", "scores.jsonl", "gates.jsonl")
# An evidence that is a description, not a file, starts with this word, so that nobody takes it for a file.
EVIDENCE_WORDS = "words:"
# An approved deviation: a difference from what the requirement asks that the owner approved before the freeze. It
# names the text asked for ("edition" or "expected") and the text delivered ("spoken" or "actual").
DEVIATION_KEYS = ("id", "unit", "edition", "expected", "spoken", "actual", "approved_by", "approved_at", "evidence")

RESULTS = ("PASS", "FAIL", "NOT TESTED")
MODALITIES = ("visual", "audio", "caption", "story", "fact", "packaging", "technical")
SEVERITIES = ("critical", "high", "medium", "low")
ROOT_CAUSES = ("creative_decision", "source_interpretation", "script_storyboard", "prompt_construction",
               "canonical_references", "model_selection", "model_configuration", "generation_algorithm",
               "quality_gate", "assembly", "orchestration", "skill_architecture", "missing_intelligence",
               "undetermined")
DEFECT_STATUSES = ("open", "fixed", "accepted", "wontfix")
STATUSES = ("VERIFIED IN REAL PRODUCTION", "VERIFIED THROUGH SEPARATE TESTING", "IMPLEMENTED — VALIDATION PENDING",
            "PARTIALLY VERIFIED", "FAILED", "NOT EXERCISED", "BLOCKED")
WINDOWS = ("24h", "72h", "7d", "28d", "90d")
METRICS = ("impressions", "ctr", "views", "retention_30s", "avg_view_duration_s", "avg_percent_viewed", "shares",
           "comments", "subs_gained", "returning_viewers", "revenue", "rpm")
VERDICT_WINDOW = "28d"   # the first window a commercial reading is taken from

_RID = re.compile(r"^R-[A-Za-z0-9][A-Za-z0-9._-]*$")
_XID = re.compile(r"^X-[A-Za-z0-9][A-Za-z0-9._-]*$")
_TID = re.compile(r"^T-[A-Za-z0-9][A-Za-z0-9._-]*$")
_RID_IN_TEXT = re.compile(r"(?<![A-Za-z0-9_-])R-[A-Za-z0-9][A-Za-z0-9._-]*")
_SLUG = re.compile(r"^[a-z][a-z0-9_-]*$")
_VID = re.compile(r"^v[1-9][0-9]*$")
_SHA = re.compile(r"^[0-9a-f]{64}$")
_EXT = re.compile(r"\.[A-Za-z][A-Za-z0-9]{0,7}$")
_TOKEN = re.compile(r"[^\s\"'`()\[\]{}<>,;:#]+")


class Refused(ValueError):
    """The protocol does not allow this write or this read; the message says why."""


# ---- small helpers ---------------------------------------------------------------------------------------------------

def _at(now=None) -> str:
    """`now` as an ISO time in UTC: a datetime, a string taken as given, or None for the current time."""
    if now is None:
        now = datetime.now(timezone.utc)
    if isinstance(now, datetime):
        if now.tzinfo is None:
            now = now.replace(tzinfo=timezone.utc)
        return now.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    return str(now)


def _text(value) -> str:
    return value.strip() if isinstance(value, str) else ""


def _num(value) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool) and value == value \
        and value not in (float("inf"), float("-inf"))


def _g(value) -> str:
    return f"{value:g}" if _num(value) else repr(value)


def _strings(value) -> bool:
    return isinstance(value, list) and all(isinstance(x, str) for x in value)


def _one_of(value, allowed) -> str:
    return f"{value!r} is not one of {', '.join(allowed)}"


def _median(values):
    v = sorted(values)
    if not v:
        return None
    mid = len(v) // 2
    return v[mid] if len(v) % 2 else (v[mid - 1] + v[mid]) / 2


def _twice(ids) -> list:
    seen, out = [], []
    for i in ids:
        if i in seen and i not in out:
            out.append(i)
        seen.append(i)
    return out


def _file_sha256(path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _under(base, rel):
    """The resolved path of `rel` under `base`, or None when it leaves `base`."""
    base = Path(base).resolve()
    full = (base / rel).resolve()
    return full if full == base or base in full.parents else None


def _load(path):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except json.JSONDecodeError as e:
        raise Refused(f"{path} is not valid JSON: {e}") from None


def _write(path, doc) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def _rows(path) -> list:
    path = Path(path)
    if not path.is_file():
        return []
    out = []
    for n, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        try:
            row = json.loads(line)
        except json.JSONDecodeError:
            row = None
        if not isinstance(row, dict):
            raise Refused(f"{path} line {n} is not a JSON row: a ledger is appended to by the commands, never edited")
        out.append(row)
    return out


def _append(path, row) -> dict:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "a", encoding="utf-8") as f:
        f.write(json.dumps(row, ensure_ascii=False) + "\n")
    return row


def _path_tokens(text):
    """The words of an evidence text as they would be read as paths: each without the punctuation of the sentence
    around it and without its "#anchor". A link (it has "://") is not a path."""
    for word in text.split():
        token = word.lstrip("\"'`([{<").rstrip("\"'`)]}>,;:.").split("#", 1)[0]
        if token and "://" not in token:
            yield token


def _evidence_problem(root, evidence, words_ok=False):
    """None when the evidence is acceptable; otherwise the reason it is not.

    The evidence of a claim (a PASS, a satisfied gate, a fixed defect) is one of two things. A file: a path that
    exists under the root, alone ("review/sheet.png", "review/sheet.png#frame-12") or named in a sentence
    ("review/a.json and review/b.json", "review/a.json: 27 groups read"). Or a description of what was inspected, which
    starts with "words:" so that it is never taken for a file. Any other text is refused: a sentence with a space in
    it is not evidence because it has a space in it.

    In every evidence, a word written as a file must exist under the root: an evidence of one word that has a "/" or
    ends in a dot extension, and in a sentence each word that ends in a dot extension of two letters or more (so
    "e.g." and "audio/picture" stay words). A path that leaves the root is not found. `words_ok` is for a record
    that claims nothing (a FAIL, a gate that is not satisfied): it may say what was seen in plain words, and the
    files it names must still exist."""
    ev = _text(evidence)
    if not ev:
        return "the evidence is empty"
    marked = ev.lower().startswith(EVIDENCE_WORDS)
    body = ev[len(EVIDENCE_WORDS):].strip() if marked else ev
    if not body:
        return f"the evidence is empty after \"{EVIDENCE_WORDS}\": say what was inspected"
    alone = len(body.split()) == 1
    found = 0
    for token in _path_tokens(body):
        ext = _EXT.search(token)
        if not ("/" in token or ext):
            continue
        full = _under(root, token)
        if full is not None and full.exists():
            found += 1
        elif alone or (ext and len(ext.group()) > 2):
            if full is None:
                return f"evidence not found under the root: {token} leaves {root}"
            return f"evidence not found: {token} is not under {root}"
    if found or marked or words_ok:
        return None
    return (f"the evidence names no file under the root: give the path of a file that exists under {root} (alone, "
            f"as path#anchor, or in a sentence), or start a description of what was inspected with \"{EVIDENCE_WORDS}\"")


def _need(value, what) -> str:
    text = _text(value)
    if not text:
        raise Refused(f"{what} is needed")
    return text


# ---- the contract ----------------------------------------------------------------------------------------------------

def prove_dir(root) -> Path:
    return Path(root) / "prove"


def contract_path(root, version) -> Path:
    return prove_dir(root) / f"contract-v{version}.json"


def contract_versions(root) -> list:
    """The contract version numbers on disk, lowest first."""
    found = []
    for p in prove_dir(root).glob("contract-v*.json"):
        m = re.fullmatch(r"contract-v([1-9][0-9]*)\.json", p.name)
        if m:
            found.append(int(m.group(1)))
    return sorted(found)


def load_contract(root, version=None) -> dict:
    """Contract `version` (default: the latest on disk) as it is on disk, draft or frozen. Nothing is checked."""
    if version is None:
        versions = contract_versions(root)
        if not versions:
            raise Refused(f"no contract under {prove_dir(root)}: prove-init writes contract-v1.json")
        version = versions[-1]
    path = contract_path(root, version)
    if not path.is_file():
        raise Refused(f"contract v{version} is not there: {path}")
    doc = _load(path)
    if not isinstance(doc, dict):
        raise Refused(f"{path} is not a contract: it is not a JSON object")
    return doc


def skeleton(title, production_prompt, section=None) -> dict:
    """An unfrozen contract v1 with the default scorecard and gates and nothing else decided: no requirement, the
    smallest budget. It does not validate until requirements are written. With `section` (eav/sections.py) the scorecard
    is the section's rubric, its common gates are added to the default ones, and the rejection criteria and the
    reference requirements of the profile are filled in; the contract records the section and the profiles file's
    version and sha256."""
    doc = {"schema": CONTRACT_SCHEMA, "version": 1, "title": title, "production_prompt": production_prompt,
            "audience": {}, "promise": "", "journey": [], "requirements": [], "rejection_criteria": [], "scenes": [],
            "scorecard": {"threshold": DEFAULT_THRESHOLD,
                          "dimensions": [{"id": i, "name": n, "weight": w} for i, n, w in DEFAULT_DIMENSIONS]},
            "gates": [{"id": i, "name": n, "owner_only": o} for i, n, o in DEFAULT_GATES],
            "budget": {"iterations_max": 1, "colab_cu_max": 0, "modal_usd_max": 0, "hosted_credits_max": 0,
                       "wall_hours_max": 0},
            "frozen": None}
    if section is not None:
        try:
            seed = sections.contract_seed(section)
        except sections.ProfilesError as e:
            raise Refused(str(e)) from None
        known = {g["id"] for g in doc["gates"]}
        doc.update(section=seed["section"], section_profiles=seed["section_profiles"], scorecard=seed["scorecard"],
                   gates=doc["gates"] + [g for g in seed["gates"] if g["id"] not in known],
                   rejection_criteria=seed["rejection_criteria"], requirements=seed["reference_requirements"],
                   notes=seed["notes"])
    return doc


def init_contract(root, title, production_prompt, section=None) -> Path:
    """Write the skeleton as contract-v1.json. Refused when the title has a contract already."""
    if contract_versions(root):
        raise Refused(f"{prove_dir(root)} holds a contract already: a contract is not written over; a change after "
                      "the freeze is a new version (prove-new-version)")
    path = contract_path(root, 1)
    _write(path, skeleton(_need(title, "the title"), _need(production_prompt, "the production prompt"), section))
    return path


def _list_of_dicts(doc, key, problems) -> list:
    value = doc.get(key, [])
    if not isinstance(value, list) or not all(isinstance(x, dict) for x in value):
        problems.append(f"{key} must be a list of objects")
        return []
    return value


def approved_deviations(requirement) -> list:
    """The ids of a requirement's approved deviations, in the contract's order."""
    listed = requirement.get("approved_deviations")
    return [d.get("id") for d in listed if isinstance(d, dict)] if isinstance(listed, list) else []


def _deviation_problems(where, requirement) -> list:
    """The problems of a requirement's optional approved_deviations list. Only the owner approves a deviation, and
    each entry says what was asked for, what was delivered instead and where the approval is recorded."""
    if "approved_deviations" not in requirement:
        return []
    listed = requirement["approved_deviations"]
    if not isinstance(listed, list) or not all(isinstance(d, dict) for d in listed):
        return [f"{where}: approved_deviations must be a list of objects"]
    problems = [f"{where}: approved deviation id {i} is used twice" for i in _twice([d.get("id") for d in listed])]
    for d in listed:
        if not _text(d.get("id")):
            problems.append(f"{where}: an approved deviation has no id")
        this = f"{where}: approved deviation {d.get('id')}"
        problems += [f"{this}: unknown key {k!r}" for k in sorted(d) if k not in DEVIATION_KEYS]
        if d.get("approved_by") != "owner":
            problems.append(f"{this}: approved_by must be \"owner\", not {d.get('approved_by')!r}")
        if not _text(d.get("evidence")):
            problems.append(f"{this}: the evidence of the approval is empty")
        if not _text(d.get("approved_at")):
            problems.append(f"{this}: approved_at, the date of the approval, is empty")
        if not (_text(d.get("edition")) or _text(d.get("expected"))) or not (_text(d.get("spoken")) or _text(d.get("actual"))):
            problems.append(f"{this}: it needs the text asked for (edition or expected) and the text delivered "
                            "(spoken or actual)")
        for key in ("unit", "edition", "expected", "spoken", "actual"):
            if key in d and not isinstance(d[key], str):
                problems.append(f"{this}: {key} must be a string")
        asked = _text(d.get("edition")) or _text(d.get("expected"))
        if asked and not letters(asked):
            problems.append(f"{this}: the text asked for has no letter or digit, so nothing says where the delivered "
                            "text goes")
    return problems


def comparison_of(requirement) -> str:
    """How a reference requirement is compared: "matched_view" (the default, and what a requirement without the field
    means) or "attributes" (references/reference-comparison.md)."""
    return requirement.get("comparison", "matched_view")


def _comparison_problems(r) -> list:
    """The problems of a requirement's optional comparison fields. A requirement that names none is a matched-view
    requirement and has none. In attribute mode the threshold is the matched-view threshold, word for word, and the
    text names every attribute, so a threshold cannot be softened and an attribute cannot be dropped unseen."""
    mode = comparison_of(r)
    if mode not in sections.COMPARISONS:
        return [f"comparison {_one_of(mode, sections.COMPARISONS)}"]
    if mode == "matched_view":
        return [f"{k} belongs to comparison \"attributes\", and this requirement compares at a matched view"
                for k in ("attributes", "framing") if k in r]
    problems = list(sections.attribute_problems(r.get("attributes"), r.get("framing")))
    if r.get("threshold") != sections.REFERENCE_THRESHOLD:
        problems.append("an attribute comparison keeps the reference threshold unchanged: "
                        f"{sections.REFERENCE_THRESHOLD!r}")
    if r.get("procedure") != sections.REFERENCE_PROCEDURE_ATTRIBUTES:
        problems.append("an attribute comparison keeps the attribute procedure unchanged: "
                        "sections.REFERENCE_PROCEDURE_ATTRIBUTES, word for word")
    text = _text(r.get("text")).lower()
    problems += [f"attribute {a['name']!r} is not named in the text" for a in r.get("attributes") or []
                 if isinstance(a, dict) and _text(a.get("name")) and _text(a.get("name")).lower() not in text]
    return problems


def method_problems(old, new) -> list:
    """How contract `new` changes the comparison method of a mandatory requirement of `old`, where the change is not
    allowed whatever the owner says: a matched-view requirement turned into attributes needs an `authority` on the
    new requirement (the owner's words, which the freeze records beside the relaxation) and an unchanged threshold.
    The names-in-text rule is validate_contract's. [] when nothing is wrong."""
    problems, kept = [], _by(new.get("requirements"), "id")
    for r in old.get("requirements", []):
        mine = kept.get(r.get("id"))
        if not (r.get("mandatory") and mine and comparison_of(r) == "matched_view" and comparison_of(mine) == "attributes"):
            continue
        rid = r.get("id")
        if not _text(mine.get("authority")):
            problems.append(f"requirement {rid} changes from matched view to attributes without an authority: the "
                            "new requirement must carry the owner's own words in `authority`")
        if mine.get("threshold") != r.get("threshold"):
            problems.append(f"requirement {rid} changes its threshold together with its method: the threshold stays "
                            "word for word")
    return problems


def reference_method_changes(root, doc) -> list:
    """method_problems against the contract `doc` supersedes; [] for a first version or an unreadable predecessor."""
    supersedes = doc.get("supersedes")
    if not isinstance(supersedes, dict) or not isinstance(supersedes.get("version"), int):
        return []
    path = contract_path(root, supersedes["version"])
    if not path.is_file():
        return []
    try:
        return method_problems(_load(path), doc)
    except (KeyError, TypeError, AttributeError):
        return []


def validate_contract(doc) -> list:
    """Every problem of a contract document, as sentences; [] when it can be frozen."""
    if not isinstance(doc, dict):
        return ["the contract is not a JSON object"]
    problems = [f"unknown top-level key {k!r}" for k in sorted(doc) if k not in CONTRACT_KEYS]
    if doc.get("schema") != CONTRACT_SCHEMA:
        problems.append(f"schema is not {CONTRACT_SCHEMA}")
    version = doc.get("version")
    if not isinstance(version, int) or isinstance(version, bool) or version < 1:
        problems.append("version must be a whole number of at least 1")
        version = None
    for key in ("title", "production_prompt"):
        if not _text(doc.get(key)):
            problems.append(f"{key} is empty")
    if not isinstance(doc.get("audience", {}), dict):
        problems.append("audience must be an object")
    if not isinstance(doc.get("promise", ""), str):
        problems.append("promise must be a string")
    for key in ("journey", "notes") + HOLD_KEYS:
        if key in doc and not _strings(doc[key]):
            problems.append(f"{key} must be a list of strings")

    requirements = _list_of_dicts(doc, "requirements", problems)
    if not requirements:
        problems.append("the contract has no requirement")
    for rid in _twice([r.get("id") for r in requirements]):
        problems.append(f"requirement id {rid} is used twice")
    for r in requirements:
        rid = r.get("id")
        if not isinstance(rid, str) or not _RID.match(rid):
            problems.append(f"requirement id {rid!r} is not of the form R-<name>")
        where = f"requirement {rid}"
        problems += [f"{where}: unknown key {k!r}" for k in sorted(r) if k not in REQUIREMENT_KEYS]
        if r.get("area") not in AREAS + SECTION_AREAS:
            problems.append(f"{where}: area {_one_of(r.get('area'), AREAS + SECTION_AREAS)}")
        if r.get("kind") not in KINDS:
            problems.append(f"{where}: kind {_one_of(r.get('kind'), KINDS)}")
        if not _text(r.get("text")):
            problems.append(f"{where}: the text is empty")
        if not isinstance(r.get("mandatory"), bool):
            problems.append(f"{where}: mandatory must be true or false")
        elif r["mandatory"] and r.get("kind") == "hypothesis":
            problems.append(f"{where}: a hypothesis is not verified and cannot be mandatory")
        elif r["mandatory"]:
            for key in ("threshold", "procedure"):
                if not _text(r.get(key)):
                    problems.append(f"{where}: a mandatory requirement needs a {key}")
        problems += _deviation_problems(where, r)
        problems += [f"{where}: {m}" for m in _comparison_problems(r)]

    rejections = _list_of_dicts(doc, "rejection_criteria", problems)
    for xid in _twice([x.get("id") for x in rejections]):
        problems.append(f"rejection criterion id {xid} is used twice")
    for x in rejections:
        xid = x.get("id")
        if not isinstance(xid, str) or not _XID.match(xid):
            problems.append(f"rejection criterion id {xid!r} is not of the form X-<name>")
        if not _text(x.get("text")):
            problems.append(f"rejection criterion {xid}: the text is empty")

    scenes = _list_of_dicts(doc, "scenes", problems)
    for sid in _twice([s.get("scene") for s in scenes]):
        problems.append(f"scene {sid} is listed twice")
    for s in scenes:
        if not _text(s.get("scene")):
            problems.append("a scene has no scene id")
        for key in ("must_show", "must_not_show"):
            if not _strings(s.get(key, [])):
                problems.append(f"scene {s.get('scene')}: {key} must be a list of strings")

    card = doc.get("scorecard")
    if not isinstance(card, dict):
        problems.append("the contract has no scorecard")
    else:
        threshold = card.get("threshold")
        if not _num(threshold) or not 0 <= threshold <= 100:
            problems.append("scorecard threshold must be a number from 0 to 100")
        if "dimension_floor_pct" in card and (not _num(card["dimension_floor_pct"])
                                              or not 0 <= card["dimension_floor_pct"] <= 100):
            problems.append("scorecard dimension_floor_pct must be a number from 0 to 100")
        dims = _list_of_dicts(card, "dimensions", problems)
        if not dims:
            problems.append("the scorecard has no dimension")
        for did in _twice([d.get("id") for d in dims]):
            problems.append(f"dimension id {did} is used twice")
        weights = []
        for d in dims:
            did = d.get("id")
            if not isinstance(did, str) or not _SLUG.match(did):
                problems.append(f"dimension id {did!r} is not a lower-case name")
            if not _text(d.get("name")):
                problems.append(f"dimension {did}: the name is empty")
            if not _num(d.get("weight")) or d["weight"] <= 0:
                problems.append(f"dimension {did}: weight must be a positive number")
            else:
                weights.append(d["weight"])
        if dims and round(sum(weights), 9) != 100:
            problems.append(f"scorecard weights sum to {_g(round(sum(weights), 9))}, not 100")

    gates = _list_of_dicts(doc, "gates", problems)
    if not gates:
        problems.append("the contract has no gate")
    for gid in _twice([g.get("id") for g in gates]):
        problems.append(f"gate id {gid} is used twice")
    for g in gates:
        gid = g.get("id")
        if not isinstance(gid, str) or not _SLUG.match(gid):
            problems.append(f"gate id {gid!r} is not a lower-case name")
        if not _text(g.get("name")):
            problems.append(f"gate {gid}: the name is empty")
        if not isinstance(g.get("owner_only"), bool):
            problems.append(f"gate {gid}: owner_only must be true or false")

    budget = doc.get("budget")
    if not isinstance(budget, dict):
        problems.append("the contract has no budget")
    else:
        for key in sorted(set(budget) - set(BUDGET_KEYS)):
            problems.append(f"unknown budget key {key!r}")
        for key in BUDGET_KEYS:
            value = budget.get(key)
            if key == "iterations_max":
                if not isinstance(value, int) or isinstance(value, bool) or value < 1:
                    problems.append("budget iterations_max must be a whole number of at least 1")
            elif not _num(value) or value < 0:
                problems.append(f"budget {key} must be a number that is not negative")

    supersedes = doc.get("supersedes")
    if supersedes is not None and version is not None:
        if version < 2:
            problems.append("contract v1 supersedes nothing")
        elif not isinstance(supersedes, dict) or supersedes.get("version") != version - 1:
            problems.append(f"supersedes must name contract v{version - 1}, the version before v{version}")
        elif not isinstance(supersedes.get("sha256"), str) or not _SHA.match(supersedes["sha256"]):
            problems.append("supersedes.sha256 is not a sha256")
    if "section" in doc and not (isinstance(doc["section"], str) and _SLUG.match(doc["section"])):
        problems.append("section must be a lower-case section id")
    if "section_profiles" in doc:
        sp = doc["section_profiles"]
        if not (isinstance(sp, dict) and isinstance(sp.get("version"), int) and isinstance(sp.get("sha256"), str)
                and _SHA.match(sp["sha256"])):
            problems.append("section_profiles must hold the profiles file's version and sha256")
    frozen = doc.get("frozen")
    if frozen is not None and not (isinstance(frozen, dict) and all(_text(frozen.get(k)) for k in ("at", "by", "sha256"))):
        problems.append("frozen must be null or hold at, by and sha256")
    return problems


def contract_sha256(doc) -> str:
    """The sha256 of the canonical JSON of the contract without its "frozen" key. Everything else is in it, the
    approved deviations of each requirement included, so that list is closed at the freeze."""
    body = {k: v for k, v in doc.items() if k != "frozen"}
    canonical = json.dumps(body, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def _shown(value) -> str:
    """A value as it is written in a list of changes: JSON on one line, cut at 80 characters."""
    text = json.dumps(value, ensure_ascii=False, sort_keys=True)
    return text if len(text) <= 80 else text[:79] + "…"


def _changes(was, now, keys=None) -> str:
    """The keys whose values differ between two objects, each as `key old -> new`; "" when none does. Every key of
    either object is compared unless `keys` names the ones to compare."""
    keys = [k for k in dict.fromkeys(list(was) + list(now))] if keys is None else keys
    return ", ".join(f"{k} {_shown(was.get(k))} -> {_shown(now.get(k))}" for k in keys if was.get(k) != now.get(k))


def _by(items, key) -> dict:
    return {x.get(key): x for x in items or [] if isinstance(x, dict)}


def validate_supersession(old, new) -> list:
    """Every way contract `new` changes a standard of contract `old`, each naming the id. The owner's own words are
    needed for all of them (`freeze`), so the list errs on the side of naming: the code cannot tell a reworded
    threshold that asks for less from one that asks for more.

    Named: a lower scorecard threshold; a dimension floor (dimension_floor_pct) lowered or removed; a scorecard dimension removed, added, renamed or re-weighted; a mandatory
    requirement removed, no longer mandatory, or changed in its area, kind, text, threshold or procedure; an approved
    deviation added to, changed in or removed from any requirement that stays; a rejection criterion removed or
    changed; a scene removed or changed; a gate removed, renamed or changed in whether it is the owner's; a budget
    figure raised.

    Not named, because it only adds: a higher threshold, a floor added or raised, a new requirement, a new rejection criterion, a new scene, a
    new gate, a lower budget figure, a requirement that becomes mandatory, and any change to a requirement that was
    not mandatory (its approved deviations excepted). [] when nothing is named."""
    problems = []
    was, now = old["scorecard"]["threshold"], new["scorecard"]["threshold"]
    if now < was:
        problems.append(f"scorecard threshold lowered from {_g(was)} to {_g(now)}")
    was, now = old["scorecard"].get("dimension_floor_pct"), new["scorecard"].get("dimension_floor_pct")
    if _num(was) and not _num(now):
        problems.append(f"scorecard dimension_floor_pct {_g(was)} removed")
    elif _num(was) and now < was:
        problems.append(f"scorecard dimension_floor_pct lowered from {_g(was)} to {_g(now)}")
    was, now = _by(old["scorecard"].get("dimensions"), "id"), _by(new["scorecard"].get("dimensions"), "id")
    for did, d in was.items():
        if did not in now:
            problems.append(f"scorecard dimension {did} removed")
        elif d != now[did]:
            problems.append(f"scorecard dimension {did} changed: {_changes(d, now[did])}")
    problems += [f"scorecard dimension {did} added" for did in now if did not in was]

    kept = _by(new.get("requirements"), "id")
    for r in old.get("requirements", []):
        rid, mine = r.get("id"), kept.get(r.get("id"))
        if r.get("mandatory"):
            if mine is None:
                problems.append(f"mandatory requirement {rid} removed")
            elif not mine.get("mandatory"):
                problems.append(f"mandatory requirement {rid} turned non-mandatory")
            elif _changes(r, mine, REQUIREMENT_TERMS):
                problems.append(f"mandatory requirement {rid} changed: {_changes(r, mine, REQUIREMENT_TERMS)}")
        if mine is None:
            continue
        was, now = _by(r.get("approved_deviations"), "id"), _by(mine.get("approved_deviations"), "id")
        problems += [f"requirement {rid}: approved deviation {did} {'changed' if did in was else 'added'}"
                     for did, d in now.items() if was.get(did) != d]
        problems += [f"requirement {rid}: approved deviation {did} removed" for did in was if did not in now]

    kept = _by(new.get("rejection_criteria"), "id")
    for x in old.get("rejection_criteria", []):
        if x["id"] not in kept:
            problems.append(f"rejection criterion {x['id']} removed")
        elif x != kept[x["id"]]:
            problems.append(f"rejection criterion {x['id']} changed: {_changes(x, kept[x['id']])}")

    kept = _by(new.get("scenes"), "scene")
    for scene in old.get("scenes", []):
        sid = scene.get("scene")
        if sid not in kept:
            problems.append(f"scene {sid} removed")
        elif scene != kept[sid]:
            problems.append(f"scene {sid} changed: {_changes(scene, kept[sid])}")

    kept = _by(new.get("gates"), "id")
    for g in old.get("gates", []):
        mine = kept.get(g["id"])
        if mine is None:
            problems.append(f"gate {g['id']} removed")
            continue
        if g.get("owner_only") and not mine.get("owner_only"):
            problems.append(f"gate {g['id']} is no longer owner-only")
        elif g.get("owner_only") != mine.get("owner_only"):
            problems.append(f"gate {g['id']} turned owner-only")
        rest = _changes(g, mine, [k for k in dict.fromkeys(list(g) + list(mine)) if k != "owner_only"])
        if rest:
            problems.append(f"gate {g['id']} changed: {rest}")

    for key in BUDGET_KEYS:
        was, now = old["budget"].get(key), new["budget"].get(key)
        if _num(was) and _num(now) and now > was:
            problems.append(f"budget {key} raised from {_g(was)} to {_g(now)}")
    return problems


def _frozen_block(doc):
    frozen = doc.get("frozen")
    return frozen if isinstance(frozen, dict) and _text(frozen.get("sha256")) else None


def check_frozen(root, version) -> list:
    """Why contract `version` cannot be relied on, [] when it can: it must be frozen, its hash must still be the one
    written at the freeze, it must be the contract each film version registered under it recorded (a version entry
    carries that contract's sha256; an entry written before the field existed has none, which reads as "not recorded"
    and is no problem), every contract it supersedes must be unchanged too, and a standard it changes must carry the
    owner's recorded words."""
    path = contract_path(root, version)
    if not path.is_file():
        return [f"contract v{version} is not there: {path}"]
    doc = _load(path)
    frozen = _frozen_block(doc) if isinstance(doc, dict) else None
    if frozen is None:
        return [f"contract v{version} is not frozen"]
    problems = []
    if doc.get("version") != version or contract_sha256(doc) != frozen["sha256"]:
        problems.append(f"contract v{version} changed after it was frozen")
    for entry in versions(root):
        recorded = entry.get("contract_sha256")
        if entry.get("contract_version") == version and recorded is not None and recorded != frozen["sha256"]:
            problems.append(f"contract v{version} is not the contract film {entry.get('version')} was registered "
                            f"under: versions.json records sha256 {recorded} and the contract is frozen as "
                            f"{frozen['sha256']}; a frozen contract is not frozen again")
    if version > 1:
        supersedes = doc.get("supersedes")
        if not isinstance(supersedes, dict) or supersedes.get("version") != version - 1:
            return problems + [f"contract v{version} does not name the contract v{version - 1} it supersedes"]
        below = check_frozen(root, version - 1)
        problems += [p for p in below if p not in problems]
        if not below:
            old = _load(contract_path(root, version - 1))
            if old["frozen"]["sha256"] != supersedes.get("sha256"):
                problems.append(f"contract v{version - 1} changed after it was frozen")
            elif not problems:
                lowered = validate_supersession(old, doc)
                if lowered and (frozen.get("relaxations") != lowered or not _text(frozen.get("owner_quote"))):
                    problems.append(f"contract v{version} relaxes v{version - 1} without the owner's recorded words: "
                                    + "; ".join(lowered))
    return problems


def relaxations(root, doc) -> list:
    """What a contract document changes in the standards of the contract it supersedes (validate_supersession); [] for
    a first version."""
    supersedes = doc.get("supersedes")
    if not isinstance(supersedes, dict) or not isinstance(supersedes.get("version"), int):
        return []
    path = contract_path(root, supersedes["version"])
    if not path.is_file():
        return []
    try:
        return validate_supersession(_load(path), doc)
    except (KeyError, TypeError, AttributeError):
        return []                        # a document too broken to compare; validate_contract says how


def _frozen_before(root, version) -> list:
    """What shows that contract `version` was frozen before, as phrases; [] when nothing does. A film version is
    registered under it or under a later contract; a later contract was written, which `new_version` does only from a
    frozen one; or no contract is frozen now and a ledger that is written only under a frozen contract holds rows.
    A film that predates the first contract and the defects found in it show nothing: they need no contract."""
    shown = []
    under = [str(v.get("version")) for v in versions(root)
             if isinstance(v.get("contract_version"), int) and v["contract_version"] >= version]
    if under:
        shown.append(f"film {', '.join(under)} is registered under it")
    later = [n for n in contract_versions(root) if n > version]
    if later:
        shown.append(f"contract v{later[0]} was written after it")
    if _latest_frozen(root) is None:
        held = [name for name in LEDGERS_UNDER_A_CONTRACT if _rows(prove_dir(root) / name)]
        if held:
            shown.append(f"{', '.join(held)} {'holds' if len(held) == 1 else 'hold'} rows, which are written only "
                         "under a frozen contract, and no contract is frozen now")
    return shown


def freeze_holds(doc) -> list:
    """What stops a draft being frozen whatever else is valid, as sentences; [] when nothing does. No ceiling above
    zero (SPENDING_CEILINGS) in a budget that has them, and a non-empty open_holds or holds list. No override."""
    out = []
    budget = doc.get("budget")
    if isinstance(budget, dict) and not any(_num(budget.get(k)) and budget[k] > 0 for k in SPENDING_CEILINGS):
        out.append("the budget sets no spending ceiling above zero (" + ", ".join(SPENDING_CEILINGS) + " are all zero)")
    for key in HOLD_KEYS:
        if isinstance(doc.get(key), list) and doc[key]:
            out.append(f"open holds: {key} lists {len(doc[key])}")
    return out


def freeze(root, version=None, by=None, now=None, owner_quote=None) -> dict:
    """Freeze a draft contract: validate it, then write its "frozen" block {at, by, sha256}. Refused when it is frozen
    already or not valid. A contract is frozen once: when a film version, a later contract or a ledger row shows that
    it was frozen before (_frozen_before), its "frozen" block was taken out by hand and it is not frozen again, with
    or without the owner's words; the file is restored and a change is a new version. A contract that supersedes
    another and changes one of its standards (validate_supersession) is refused unless `owner_quote` holds the owner's
    own words; they are then recorded with the list under "frozen" as "relaxations" and "owner_quote"."""
    if version is None:
        on_disk = contract_versions(root)
        version = on_disk[-1] if on_disk else None
    doc = load_contract(root, version)
    if doc.get("frozen"):
        raise Refused(f"contract v{version} is frozen already: a frozen contract is not changed; a change is a new "
                      "version (prove-new-version)")
    before = _frozen_before(root, version)
    if before:
        raise Refused(f"contract v{version} cannot be frozen again: {'; '.join(before)}. It was frozen before and its "
                      "\"frozen\" block is gone. Restore the file as it was frozen; a change is a new version "
                      "(prove-new-version)")
    problems = validate_contract(doc)
    if doc.get("version") != version:
        problems.append(f"the file contract-v{version}.json says it is version {doc.get('version')!r}")
    problems += freeze_holds(doc)
    if problems:
        raise Refused(f"contract v{version} cannot be frozen: " + "; ".join(problems))
    by = _need(by, "who freezes the contract (by)")
    block = {"at": _at(now), "by": by, "sha256": contract_sha256(doc)}
    if version > 1:
        supersedes = doc.get("supersedes")
        if not isinstance(supersedes, dict):
            raise Refused(f"contract v{version} does not name the contract v{version - 1} it supersedes: a later "
                          "version is made with prove-new-version")
        below = check_frozen(root, version - 1)
        old = None if below else _load(contract_path(root, version - 1))
        if below or old["frozen"]["sha256"] != supersedes.get("sha256"):
            raise Refused("; ".join(below) or f"contract v{version - 1} changed after it was frozen")
        method = method_problems(old, doc)
        if method:
            raise Refused(f"contract v{version} changes a comparison method: " + "; ".join(method))
        lowered = validate_supersession(old, doc)
        if lowered:
            if not _text(owner_quote):
                raise Refused(f"contract v{version} relaxes v{version - 1}: " + "; ".join(lowered) + ". Only the "
                              "owner's own words (owner_quote) allow a change to a frozen standard; nobody else "
                              "relaxes a contract")
            block["relaxations"] = lowered
            block["owner_quote"] = owner_quote.strip()
    doc["frozen"] = block
    _write(contract_path(root, version), doc)
    return doc


def _latest_frozen(root):
    """The number of the latest contract that carries a frozen block, or None."""
    for n in reversed(contract_versions(root)):
        doc = _load(contract_path(root, n))
        if isinstance(doc, dict) and _frozen_block(doc):
            return n
    return None


def governing(root) -> dict:
    """The contract every ledger and the verdict read: the latest frozen one. Refused when no contract is frozen, when
    it or a contract it supersedes changed after its freeze or is not the contract a film version recorded at its
    registration (check_frozen), or when a film version was registered under a later contract that is not frozen
    now."""
    n = _latest_frozen(root)
    if n is None:
        raise Refused(f"no frozen contract under {prove_dir(root)}: write it (prove-init), check it (prove-check) and "
                      "freeze it (prove-freeze) first")
    problems = check_frozen(root, n)
    used = [v.get("contract_version") for v in versions(root) if isinstance(v.get("contract_version"), int)]
    if used and max(used) > n:
        problems.append(f"contract v{max(used)} changed after it was frozen: a film version was registered under it "
                        "and it is not frozen now")
    if problems:
        raise Refused("; ".join(problems))
    return load_contract(root, n)


def new_version(root, reason, by, now=None) -> dict:
    """Copy the latest frozen contract to the next version number as a draft that names what it supersedes and why.
    The frozen contract is left as it is and keeps governing until the draft is frozen."""
    old = governing(root)
    n = old["version"]
    latest = contract_versions(root)[-1]
    if latest != n:
        raise Refused(f"contract v{latest} is a draft already: edit it and freeze it (prove-freeze)")
    new = {k: v for k, v in json.loads(json.dumps(old)).items() if k not in ("frozen", "supersedes")}
    new["version"] = n + 1
    new["supersedes"] = {"version": n, "sha256": old["frozen"]["sha256"],
                         "reason": _need(reason, "the reason for a new contract version"),
                         "by": _need(by, "who opens the new version (by)"), "at": _at(now)}
    new["frozen"] = None
    _write(contract_path(root, n + 1), new)
    return new


# ---- versions of the film --------------------------------------------------------------------------------------------

def versions_path(root) -> Path:
    return prove_dir(root) / "versions.json"


def versions(root) -> list:
    """The registered film versions, v1 first."""
    path = versions_path(root)
    if not path.is_file():
        return []
    doc = _load(path)
    if not isinstance(doc, dict) or not isinstance(doc.get("versions"), list):
        raise Refused(f"{path} is not a versions file")
    return doc["versions"]


def _vnum(version) -> int:
    return int(str(version)[1:])


def version_entry(root, version) -> dict:
    """The entry of a registered version; "baseline" is v1. Refused when it is not registered."""
    vid = "v1" if version == "baseline" else version
    for entry in versions(root):
        if entry.get("version") == vid:
            return entry
    raise Refused(f"{vid} is not registered in {versions_path(root)} (prove-version)")


def register_version(root, version, film_sha256, by=None, film_path=None, duration_s=None, manifest=(),
                     predates_contract=False, spend=None, note="", now=None) -> dict:
    """Register film version `version` by its sha256. Ids run v1, v2, ... in order; v1 is the baseline. An id that is
    registered already with another sha256 is refused (a version is immutable); with the same sha256 the existing
    entry is returned and nothing is written. Each manifest path is relative to the root, must exist and is hashed
    from disk. `spend` holds the acceptance run's cumulative spend up to this version, by the keys of SPEND_KEYS;
    give every figure the contract budgets, 0 included, since the verdict reads a figure that is not here as "not
    recorded" (iterations are counted from the versions and need not be given). A version needs a frozen contract
    unless `predates_contract` says the film was made before one was written. The entry carries the number and the
    sha256 of the contract that governed the registration (both None when no contract was frozen yet)."""
    if not isinstance(version, str) or not _VID.match(version):
        raise Refused(f"version {version!r} is not of the form v1, v2, ...")
    if not isinstance(film_sha256, str) or not _SHA.match(film_sha256):
        raise Refused(f"film_sha256 {film_sha256!r} is not a sha256 (64 lower-case hex digits)")
    existing = versions(root)
    for entry in existing:
        if entry["version"] == version:
            if entry["film_sha256"] != film_sha256:
                raise Refused(f"{version} is immutable: it is registered with film sha256 {entry['film_sha256']}; a "
                              f"different film is v{len(existing) + 1}")
            return entry
    if version != f"v{len(existing) + 1}":
        raise Refused(f"the next version is v{len(existing) + 1}, not {version}: versions are registered in order")
    for entry in existing:
        if entry["film_sha256"] == film_sha256:
            raise Refused(f"{version} would be the same film as {entry['version']} (the same sha256): a new version is "
                          "a different master")
    by = _need(by, "who registers the version (by)")
    if _latest_frozen(root) is None:
        if not predates_contract:
            raise Refused(f"no frozen contract under {prove_dir(root)}: freeze the contract first, or register the "
                          "film as one that predates it (predates_contract)")
        contract_version = contract_sha = None
    else:
        contract = governing(root)
        contract_version, contract_sha = contract["version"], contract["frozen"]["sha256"]
    if film_path is not None:
        full = Path(film_path) if Path(film_path).is_absolute() else _under(root, film_path)
        if full is not None and full.is_file() and _file_sha256(full) != film_sha256:
            raise Refused(f"film_sha256 does not match the file at {film_path}: the file's sha256 is {_file_sha256(full)}")
    if duration_s is not None and (not _num(duration_s) or duration_s <= 0):
        raise Refused(f"duration_s {duration_s!r} is not a positive number of seconds")
    listed = []
    for rel in manifest or ():
        full = None if Path(rel).is_absolute() else _under(root, rel)
        if full is None:
            raise Refused(f"manifest path {rel} is outside the root {root}: a manifest path is relative to the root")
        if not full.is_file():
            raise Refused(f"manifest path not found: {rel} (under {root})")
        listed.append({"path": Path(rel).as_posix(), "sha256": _file_sha256(full)})
    spend = dict(spend or {})
    for key, value in spend.items():
        if key not in SPEND_KEYS:
            raise Refused(f"spend key {_one_of(key, tuple(SPEND_KEYS))}")
        if not _num(value) or value < 0:
            raise Refused(f"spend {key} {value!r} is not a number that is not negative")
    entry = {"version": version, "film_sha256": film_sha256, "film_path": film_path, "duration_s": duration_s,
             "registered_at": _at(now), "by": by, "contract_version": contract_version,
             "contract_sha256": contract_sha, "predates_contract": bool(predates_contract), "manifest": listed,
             "spend": spend, "note": note or ""}
    _write(versions_path(root), {"schema": VERSIONS_SCHEMA, "versions": existing + [entry]})
    return entry


# ---- the test ledger -------------------------------------------------------------------------------------------------

def tests_path(root) -> Path:
    return prove_dir(root) / "tests.jsonl"


def tests(root, version=None) -> list:
    """The latest row per (test_id, version), in the order the tests were first recorded; one version when given."""
    latest = {}
    for row in _rows(tests_path(root)):
        latest[(row.get("test_id"), row.get("version"))] = row
    return [r for r in latest.values() if version is None or r.get("version") == version]


def result_label(result, deviations=()) -> str:
    """A test result as it is printed: the result, and the approved deviations it relied on when there are any, as in
    "PASS (2 approved deviations: D-01, D-02)"."""
    ids = list(deviations or ())
    if not ids:
        return result
    return f"{result} ({len(ids)} approved deviation{'' if len(ids) == 1 else 's'}: {', '.join(ids)})"


def record_test(root, test_id, requirement, version, expected, actual, evidence, result, by, negative=False,
                now=None, deviations=None) -> dict:
    """Append one test row. The contract must be frozen and unchanged, the requirement one of its requirement or
    rejection ids, the version registered. PASS and FAIL need what was actually seen and the evidence. The evidence
    of a PASS is a file that exists under the root or a description that starts with "words:"; a FAIL may give it in
    plain words; a file named in either must exist (_evidence_problem). NOT TESTED needs the reason in `actual`.
    `negative` marks a test that gave the check a known-bad input: it passes when the check rejected it, and it says
    nothing about the film, so negative tests alone never pass a requirement. `deviations` names the approved
    deviations of the requirement that the result relied on; an id the frozen contract does not list for that
    requirement is refused, so a difference nobody approved cannot be passed as one."""
    contract = governing(root)
    vid = version_entry(root, version)["version"]
    by_id = {r["id"]: r for r in contract["requirements"]}
    known = list(by_id) + [x["id"] for x in contract.get("rejection_criteria", [])]
    if requirement not in known:
        raise Refused(f"{requirement} is not a requirement or rejection criterion of contract v{contract['version']}")
    if not isinstance(test_id, str) or not _TID.match(test_id):
        raise Refused(f"test id {test_id!r} is not of the form T-<name>")
    if result not in RESULTS:
        raise Refused(f"result {_one_of(result, RESULTS)}")
    for row in _rows(tests_path(root)):
        if row.get("test_id") == test_id and row.get("requirement") != requirement:
            raise Refused(f"{test_id} is recorded against {row.get('requirement')}: a test keeps its requirement; "
                          "give the new test another id")
    relied = []
    for dev in deviations or ():
        if dev not in approved_deviations(by_id.get(requirement, {})):
            raise Refused(f"{test_id}: {dev} is not an approved deviation of {requirement} in contract "
                          f"v{contract['version']}; a deviation is approved by the owner in the contract before the "
                          "freeze, and a new one needs a new contract version")
        if dev not in relied:
            relied.append(dev)
    by = _need(by, "who ran the test (by)")
    if result == "NOT TESTED":
        if not _text(actual):
            raise Refused(f"{test_id}: NOT TESTED needs the reason it was not tested, in actual")
    else:
        if not _text(actual):
            raise Refused(f"{test_id}: {result} needs the actual result that was seen")
        if not _text(evidence):
            raise Refused(f"{test_id}: {result} needs the evidence: a file under the root, or what was inspected")
        problem = _evidence_problem(root, evidence, words_ok=result == "FAIL")
        if problem:
            raise Refused(f"{test_id}: {problem}")
    row = {"test_id": test_id, "requirement": requirement, "version": vid, "expected": expected, "actual": actual,
           "evidence": evidence or "", "result": result, "negative": bool(negative), "by": by, "at": _at(now)}
    if relied:
        row["deviations"] = relied
    return _append(tests_path(root), row)


def _status(rows) -> str:
    """FAIL when any latest row is FAIL. PASS when every latest row is PASS and at least one of them is not a negative
    test: a negative test shows that the check rejects a known-bad input, not that the film meets the requirement, so
    negative rows alone are NOT TESTED. Otherwise NOT TESTED."""
    results = [r.get("result") for r in rows]
    if "FAIL" in results:
        return "FAIL"
    tested = any(r.get("result") == "PASS" and not r.get("negative") for r in rows)
    return "PASS" if tested and all(r == "PASS" for r in results) else "NOT TESTED"


def test_summary(root, version) -> dict:
    """The state of every requirement and rejection criterion of the governing contract for one film version. A
    requirement with no test row, or with negative test rows only, is NOT TESTED. Each requirement also carries the
    approved deviations the contract lists for it and the ones its latest test rows relied on. `negative_coverage`
    says, for each area that has a mandatory requirement, whether at least one negative test of that area passed."""
    contract = governing(root)
    vid = version_entry(root, version)["version"]
    rows = tests(root, vid)
    by_req = {}
    for row in rows:
        by_req.setdefault(row.get("requirement"), []).append(row)
    requirements, coverage = {}, {}
    for r in contract["requirements"]:
        mine = by_req.get(r["id"], [])
        listed = approved_deviations(r)
        relied = {d for t in mine for d in t.get("deviations", [])}
        requirements[r["id"]] = {"status": _status(mine), "mandatory": r["mandatory"], "area": r["area"],
                                 "kind": r["kind"], "tests": [t["test_id"] for t in mine],
                                 "approved_deviations": listed, "deviations": [d for d in listed if d in relied]}
        if r["mandatory"]:
            coverage[r["area"]] = coverage.get(r["area"], False) or any(
                t.get("negative") and t.get("result") == "PASS" for t in mine)
    rejections = {x["id"]: {"status": _status(by_req.get(x["id"], [])),
                            "tests": [t["test_id"] for t in by_req.get(x["id"], [])]}
                  for x in contract.get("rejection_criteria", [])}
    counts = dict.fromkeys(RESULTS, 0)
    for item in list(requirements.values()) + list(rejections.values()):
        counts[item["status"]] += 1
    return {"version": vid, "contract_version": contract["version"], "requirements": requirements,
            "rejections": rejections, "counts": counts, "negative_coverage": coverage, "tests": rows}



# ---- the defect ledger -----------------------------------------------------------------------------------------------

def defects_path(root) -> Path:
    return prove_dir(root) / "defects.jsonl"


def defects(root) -> list:
    """The latest row per defect id, in id order."""
    latest = {}
    for row in _rows(defects_path(root)):
        latest[row.get("id")] = row
    return list(latest.values())


def add_defect(root, version, modality, severity, description, root_cause, found_by, t_start=None, t_end=None,
               scene=None, systemic=False, now=None) -> dict:
    """Append a new open defect with the next id (D-001, D-002, ...). `t_start` and `t_end` are seconds in the master
    of that version, or None when the defect has no place in time."""
    entry = version_entry(root, version)
    if modality not in MODALITIES:
        raise Refused(f"modality {_one_of(modality, MODALITIES)}")
    if severity not in SEVERITIES:
        raise Refused(f"severity {_one_of(severity, SEVERITIES)}")
    if root_cause not in ROOT_CAUSES:
        raise Refused(f"root cause {_one_of(root_cause, ROOT_CAUSES)}")
    description = _need(description, "the description of the defect")
    found_by = _need(found_by, "who found the defect (found_by)")
    for name, value in (("t_start", t_start), ("t_end", t_end)):
        if value is not None and (not _num(value) or value < 0):
            raise Refused(f"{name} {value!r} is not a number of seconds in the master")
    if t_start is not None and t_end is not None and t_end < t_start:
        raise Refused(f"t_end is before t_start ({_g(t_end)} < {_g(t_start)})")
    duration = entry.get("duration_s")
    if _num(duration) and any(t is not None and t > duration for t in (t_start, t_end)):
        raise Refused(f"the time is past the end of the master of {entry['version']} ({_g(duration)} s)")
    number = 1 + max([int(d["id"][2:]) for d in defects(root)] or [0])
    return _append(defects_path(root), {
        "id": f"D-{number:03d}", "version": entry["version"], "t_start": t_start, "t_end": t_end, "scene": scene,
        "modality": modality, "severity": severity, "description": description, "root_cause": root_cause,
        "systemic": bool(systemic), "found_by": found_by, "status": "open", "resolution": None, "at": _at(now)})


def resolve_defect(root, defect_id, status, resolution, by, now=None, owner_quote=None, duplicate_of=None) -> dict:
    """Append a new row for an existing defect with its new status; the earlier rows stay. "fixed" needs a resolution
    {"fixed_in": a registered version later than the one the defect was found in, "evidence": a file under the root or
    a description that starts with "words:", "regression_checked": true}. "accepted" and "wontfix" need {"reason"},
    and for a critical or a high defect the owner's own words in `owner_quote`: the maker does not wave away what
    holds the verdict. "open" opens it again.

    One exception needs no quote: "wontfix" with `duplicate_of` (or resolution["duplicate_of"]), the id of another
    defect that carries the same finding. That defect must be open, at least as severe, and found in the same version
    or an earlier one, so the finding still stands wherever this one stood and is counted once. A row written before
    this rule (a high defect left with a reason only) still loads as it is."""
    ledger = {d["id"]: d for d in defects(root)}
    current = ledger.get(defect_id)
    if current is None:
        raise Refused(f"{defect_id} is not in the defect ledger {defects_path(root)}")
    if status not in DEFECT_STATUSES:
        raise Refused(f"status {_one_of(status, DEFECT_STATUSES)}")
    by = _need(by, "who resolves the defect (by)")
    resolution = dict(resolution or {})
    if duplicate_of is None:
        duplicate_of = resolution.get("duplicate_of")
    if duplicate_of is not None and status != "wontfix":
        raise Refused(f"{defect_id}: duplicate_of goes with wontfix: a duplicate is left because another defect "
                      f"carries the finding, not {status}")
    if status == "fixed":
        fixed_in = resolution.get("fixed_in")
        if not isinstance(fixed_in, str) or not _VID.match(fixed_in):
            raise Refused(f"{defect_id}: fixed needs fixed_in, the version the fix is in")
        version_entry(root, fixed_in)
        if _vnum(fixed_in) <= _vnum(current["version"]):
            raise Refused(f"{defect_id}: fixed_in {fixed_in} is not later than {current['version']}, where the defect "
                          "was found; a registered version does not change")
        if not _text(resolution.get("evidence")):
            raise Refused(f"{defect_id}: fixed needs the evidence that the defect is gone")
        problem = _evidence_problem(root, resolution["evidence"])
        if problem:
            raise Refused(f"{defect_id}: {problem}")
        if resolution.get("regression_checked") is not True:
            raise Refused(f"{defect_id}: fixed needs regression_checked true: the fix was checked for what it broke")
    elif status in ("accepted", "wontfix"):
        if not _text(resolution.get("reason")):
            raise Refused(f"{defect_id}: {status} needs a reason")
        severity = current["severity"]
        if duplicate_of is not None:
            other = ledger.get(duplicate_of)
            if other is None:
                raise Refused(f"{defect_id}: duplicate_of {duplicate_of} is not in the defect ledger {defects_path(root)}")
            if duplicate_of == defect_id:
                raise Refused(f"{defect_id} cannot be left as a duplicate of itself")
            if other["status"] != "open":
                raise Refused(f"{defect_id}: {duplicate_of} is {other['status']}, not open: a duplicate is left only "
                              "while the defect that carries the finding stands")
            if SEVERITIES.index(other["severity"]) > SEVERITIES.index(severity):
                raise Refused(f"{defect_id}: {duplicate_of} is {other['severity']}, less severe than {severity}: the "
                              "finding would count for less")
            if _vnum(other["version"]) > _vnum(current["version"]):
                raise Refused(f"{defect_id}: {duplicate_of} was found in {other['version']}, after "
                              f"{current['version']}: the finding would no longer stand against {current['version']}")
            resolution["duplicate_of"] = duplicate_of
        elif severity in ("critical", "high") and not _text(owner_quote):
            raise Refused(f"{defect_id} is {severity}: only the owner, in the owner's own words (owner_quote), leaves "
                          f"a {severity} defect {status}; a duplicate of an open defect that is at least as severe "
                          "is left as wontfix with duplicate_of")
        if _text(owner_quote):
            resolution["owner_quote"] = owner_quote.strip()
    resolution["by"] = by
    return _append(defects_path(root), dict(current, status=status, resolution=resolution, at=_at(now)))


def _open_at(defect, number) -> bool:
    """Whether a defect is in film version number `number` and not waived: it was found in that version or an earlier
    one, and it is open, or fixed only in a later version."""
    if _vnum(defect["version"]) > number:
        return False
    if defect["status"] == "open":
        return True
    return defect["status"] == "fixed" and _vnum(defect["resolution"]["fixed_in"]) > number


def open_defects(root, version) -> list:
    """The defects that stand against a film version (see _open_at), in id order."""
    number = _vnum(version_entry(root, version)["version"])
    return [d for d in defects(root) if _open_at(d, number)]


# ---- reviewer scorecards ---------------------------------------------------------------------------------------------

def scores_path(root) -> Path:
    return prove_dir(root) / "scores.jsonl"


def scores(root, version) -> list:
    """The latest scorecard per reviewer for one film version, in the order the reviewers first scored."""
    latest = {}
    for row in _rows(scores_path(root)):
        if row.get("version") == version:
            latest[row.get("reviewer")] = row
    return list(latest.values())


def record_score(root, version, reviewer, scores, inspected, independent=False, notes="", now=None) -> dict:
    """Append one reviewer's scorecard. Every dimension of the governing contract needs a key. Its value is a number
    from 0 to 10, or null when the reviewer could not inspect that dimension (audio a reviewer cannot hear, for
    example); null is accepted only when the dimension id is listed in inspected["not_inspected"]. `inspected` says
    what the reviewer looked at: {"frames": int, "audio_heard": bool, "full_master": bool, "not_inspected": [str]}."""
    contract = governing(root)
    vid = version_entry(root, version)["version"]
    reviewer = _need(reviewer, "the reviewer's name")
    if not (isinstance(inspected, dict) and isinstance(inspected.get("frames"), int)
            and not isinstance(inspected.get("frames"), bool) and inspected["frames"] >= 0
            and isinstance(inspected.get("audio_heard"), bool) and isinstance(inspected.get("full_master"), bool)
            and _strings(inspected.get("not_inspected"))):
        raise Refused("inspected must say what was looked at: frames (a count), audio_heard and full_master (true or "
                      "false) and not_inspected (a list)")
    if not isinstance(scores, dict):
        raise Refused("scores must map each dimension id to a score from 0 to 10, or to null")
    ids = [d["id"] for d in contract["scorecard"]["dimensions"]]
    for key in scores:
        if key not in ids:
            raise Refused(f"{key} is not a dimension of contract v{contract['version']} ({', '.join(ids)})")
    for did in ids:
        if did not in scores:
            raise Refused(f"dimension {did} is missing: score it from 0 to 10, or give null with {did!r} in "
                          "inspected.not_inspected")
        value = scores[did]
        if value is None:
            if did not in inspected["not_inspected"]:
                raise Refused(f"dimension {did}: a null score needs {did!r} in inspected.not_inspected")
        elif not _num(value) or not 0 <= value <= 10:
            raise Refused(f"dimension {did}: {value!r} is not a score from 0 to 10")
    return _append(scores_path(root), {"version": vid, "reviewer": reviewer, "independent": bool(independent),
                                       "scores": {d: scores[d] for d in ids}, "inspected": inspected,
                                       "notes": notes or "", "at": _at(now)})


HEARD_DIMENSION = re.compile(r"audio|voice|music|sound")
SEEN_DIMENSION = re.compile(r"visual|motion|composition|picture")


def _inspected(row, dimension) -> bool:
    """Whether the reviewer of a scorecard row inspected a dimension, by what the row itself says: the dimension is
    not in its not_inspected list, "audio" needs audio_heard and "visual" needs at least one frame read. A score for
    a dimension the reviewer did not inspect is not a score of it."""
    seen = row["inspected"]
    if dimension in seen["not_inspected"]:
        return False
    if HEARD_DIMENSION.search(dimension):           # by what the id names, not only the literal "audio"
        return bool(seen["audio_heard"])
    if SEEN_DIMENSION.search(dimension):
        return seen["frames"] > 0
    return True


def _medians(rows, dims) -> dict:
    return {d: _median([r["scores"][d] for r in rows if r["scores"].get(d) is not None and _inspected(r, d)])
            for d in dims}


def _weighted(contract, values):
    """The 0-100 total of {dimension id: 0-10 score}: the sum of weight * score / 10. None when a score is missing."""
    dims = contract["scorecard"]["dimensions"]
    if any(values.get(d["id"]) is None for d in dims):
        return None
    return round(sum(d["weight"] * values[d["id"]] / 10 for d in dims), 2)


def _short_of(contract, values, threshold):
    """The exact 0-100 total when it is below the threshold, else None (also when a score is missing). The pass mark is
    held against this figure, never the rounded one that is shown: 89.9975 does not reach 90."""
    dims = contract["scorecard"]["dimensions"]
    if any(values.get(d["id"]) is None for d in dims):
        return None
    total = sum(Fraction(str(d["weight"])) * Fraction(str(values[d["id"]])) / 10 for d in dims)
    return float(total) if total < Fraction(str(threshold)) else None


def score_summary(root, contract, version) -> dict:
    """The scorecards of one film version against a contract's dimensions:

    reviewers           each reviewer's own weighted total (None when the reviewer left a dimension null)
    dimension_medians   per dimension, the median over the reviewers who inspected it and scored it (_inspected; None
                        when nobody did: an audio score from a reviewer who did not hear the film does not count)
    unscored            the dimensions nobody who inspected them scored
    median              the weighted 0-100 total of the dimension medians; None while any dimension is unscored
    independent_medians, independent_median
                        the same two figures from the independent reviewers who went through the whole master only:
                        a maker's or a sample reviewer's marks never lift the score acceptance rests on
    not_inspected       what no reviewer inspected: "visual" (no frame read), "audio" (nobody heard it), "full_master"
                        (nobody went through the whole master), and every item all reviewers list as not inspected"""
    vid = "v1" if version == "baseline" else version
    rows = scores(root, vid)
    dims = [d["id"] for d in contract["scorecard"]["dimensions"]]
    medians = _medians(rows, dims)
    own = _medians([r for r in rows if r["independent"] and r["inspected"]["full_master"]], dims)
    missing = []
    if not any(r["inspected"]["frames"] > 0 for r in rows):
        missing.append("visual")
    if not any(r["inspected"]["audio_heard"] for r in rows):
        missing.append("audio")
    if not any(r["inspected"]["full_master"] for r in rows):
        missing.append("full_master")
    for item in (rows[0]["inspected"]["not_inspected"] if rows else []):
        if item not in missing and all(item in r["inspected"]["not_inspected"] for r in rows):
            missing.append(item)
    return {"version": vid,
            "reviewers": [{"reviewer": r["reviewer"], "independent": r["independent"],
                           "score": _weighted(contract, r["scores"]), "inspected": r["inspected"]} for r in rows],
            "median": _weighted(contract, medians),
            "independent_medians": own, "independent_median": _weighted(contract, own),
            "independent_reviewers": sum(1 for r in rows if r["independent"]),
            "dimension_medians": medians, "unscored": [d for d in dims if medians[d] is None],
            "not_inspected": missing}


# ---- gates -----------------------------------------------------------------------------------------------------------

def gates_path(root) -> Path:
    return prove_dir(root) / "gates.jsonl"


def record_gate(root, gate, version, satisfied, evidence, by, owner_quote=None, now=None) -> dict:
    """Append one gate record. Evidence is always needed: for a satisfied gate a file that exists under the root or
    a description that starts with "words:"; a gate recorded as not satisfied may say why in plain words
    (_evidence_problem). A gate the contract marks owner_only is recorded as satisfied only with the owner's own
    words in `owner_quote`; no reviewer and no tool satisfies it. The one exception is a gate named
    PERSON_VIEWING_GATE (no person is asked to watch): an independent review (eav.indreview) accepting this version's
    film_sha256 satisfies it, and the record cites that review instead of any words."""
    contract = governing(root)
    entry = version_entry(root, version)
    vid = entry["version"]
    known = {g["id"]: g for g in contract["gates"]}
    if gate not in known:
        raise Refused(f"gate {gate} is not a gate of contract v{contract['version']} ({', '.join(known)})")
    if not isinstance(satisfied, bool):
        raise Refused("satisfied must be true or false")
    by = _need(by, "who records the gate (by)")
    review = None
    if satisfied and known[gate]["owner_only"] and not _text(owner_quote) \
            and known[gate]["name"] == PERSON_VIEWING_GATE:
        review, why = indreview.find(root, "film_master", entry["film_sha256"])
        if not review:
            raise Refused(f"gate {gate} ({PERSON_VIEWING_GATE}) needs no person, but an independent review of this "
                          f"master: {indreview.how('film_master', entry['film_sha256'])} ({why})")
    if satisfied and known[gate]["owner_only"] and not _text(owner_quote) and not review:
        raise Refused(f"gate {gate} ({known[gate]['name']}) is the owner's: only the owner, in the owner's own words "
                      "(owner_quote), satisfies it")
    if not _text(evidence):
        raise Refused(f"gate {gate} needs the evidence: a file under the root, or what was inspected")
    problem = _evidence_problem(root, evidence, words_ok=not satisfied)
    if problem:
        raise Refused(f"gate {gate}: {problem}")
    return _append(gates_path(root), {"gate": gate, "version": vid, "satisfied": satisfied, "evidence": evidence,
                                      "by": by, "owner_quote": owner_quote.strip() if _text(owner_quote) else None,
                                      "at": _at(now), **({"independent_review": review} if review else {})})


def gate_status(root, contract, version) -> dict:
    """Each gate of the contract for one film version, from its latest record; a gate with no record is not
    satisfied, and neither is an owner-only gate whose latest record carries no owner's words, however it got into
    the ledger."""
    vid = "v1" if version == "baseline" else version
    latest = {}
    for row in _rows(gates_path(root)):
        if row.get("version") == vid:
            latest[row.get("gate")] = row
    out = {}

    def reviewed(g, row):   # the cited review is read again: it must still accept this version's master
        if g["name"] != PERSON_VIEWING_GATE or not row.get("independent_review"):
            return False
        now_, _ = indreview.find(root, "film_master", version_entry(root, version)["film_sha256"])
        return bool(now_) and now_["record_sha256"] == row["independent_review"].get("record_sha256")

    for g in contract["gates"]:
        row = latest.get(g["id"])
        out[g["id"]] = {"name": g["name"], "owner_only": g["owner_only"],
                        "satisfied": bool(row and row.get("satisfied") is True
                                          and (not g["owner_only"] or _text(row.get("owner_quote"))
                                               or reviewed(g, row))),
                        "evidence": row.get("evidence") if row else None, "by": row.get("by") if row else None,
                        "at": row.get("at") if row else None}
    return out


# ---- verdict and comparison ------------------------------------------------------------------------------------------

def _budget_reasons(contract, entry) -> list:
    """Why a film version is not shown to be within the contract's budget, as verdict reasons; [] when it is.

    Iterations are counted, not declared: film vN is N - 1 versions after the baseline, and a higher figure recorded
    in the version's spend is taken instead. Every other figure of the budget is held against the cumulative spend
    recorded with the version (SPEND_KEYS). A figure with no recorded spend is "not recorded": it is not over the
    budget and it is not within it, so it holds the verdict until a version is registered with it."""
    out = []
    vid, spend, budget = entry["version"], entry.get("spend") or {}, contract["budget"]
    made = _vnum(vid) - 1
    for key, cap_key in SPEND_KEYS.items():
        value, cap = spend.get(key), budget.get(cap_key)
        counted = key == "iterations" and not (_num(value) and value > made)
        if counted:
            value = made
        if not _num(value):
            out.append(f"spend {key} is not recorded for {vid}: the budget {cap_key} {_g(cap)} is not shown to hold")
        elif _num(cap) and value > cap:
            out.append(f"spend {key} {_g(value)} is over the budget {cap_key} {_g(cap)}"
                       + (f": {vid} is {made} version{'' if made == 1 else 's'} after the baseline" if counted else ""))
    return out


def verdict(root, version) -> dict:
    """The acceptance verdict of one film version against the governing contract.

    ACCEPTED only when all of these hold: the contract is frozen, unchanged and the one the film versions were
    registered under (otherwise this is refused); every gate's latest record is satisfied; no mandatory requirement
    is FAIL or NOT TESTED (negative tests alone are NOT TESTED); every rejection criterion has a PASS test (the film
    was checked and is free of it) and none a FAIL test; no critical
    or high defect stands against the version; every scorecard dimension has a score from a reviewer who inspected
    it and the weighted total of the dimension medians is at least the threshold; at least one scorecard is from an
    independent reviewer who inspected the whole master; nothing is listed as not inspected by every reviewer; the
    version is within the iterations the budget allows, counted from the registered versions, and every other budget
    figure has a recorded spend that is within it. A scorecard that sets dimension_floor_pct also needs every dimension
    median to be at least that percentage of 10, however high the total.
    REJECTED when a mandatory requirement is FAIL, a rejection criterion has a FAIL test or a critical defect is open.
    ACCEPTANCE PENDING otherwise. A score never makes up for a gate, a test or a defect."""
    contract = governing(root)
    entry = version_entry(root, version)
    vid = entry["version"]
    summary = test_summary(root, vid)
    gates = gate_status(root, contract, vid)
    card = score_summary(root, contract, vid)
    reasons, rejected = [], False
    for rid, r in summary["requirements"].items():
        if r["mandatory"] and r["status"] != "PASS":
            reasons.append(f"mandatory requirement {rid} is {r['status']}")
            rejected = rejected or r["status"] == "FAIL"
    for xid, x in summary["rejections"].items():
        if x["status"] == "FAIL":
            reasons.append(f"rejection criterion {xid} has a FAIL test")
            rejected = True
        elif x["status"] != "PASS":   # nobody looked: the film is not shown to be free of it
            reasons.append(f"rejection criterion {xid} is NOT TESTED: no test shows the film is free of it")
    for gid, g in gates.items():
        if not g["satisfied"]:
            reasons.append(f"gate {gid} ({g['name']}) is not satisfied" + ("" if g["at"] else " (no record)"))
    standing = open_defects(root, vid)
    by_severity = {s: [d["id"] for d in standing if d["severity"] == s] for s in SEVERITIES}
    if by_severity["critical"]:
        reasons.append("open critical defect(s): " + ", ".join(by_severity["critical"]))
        rejected = True
    if by_severity["high"]:
        reasons.append("open high defect(s): " + ", ".join(by_severity["high"]))
    threshold = contract["scorecard"]["threshold"]
    floor = contract["scorecard"].get("dimension_floor_pct")
    if not card["reviewers"]:
        reasons.append("no reviewer score is recorded")
    else:
        reasons += [f"dimension {d} has no score: no reviewer inspected it" for d in card["unscored"]]
        short = _short_of(contract, card["dimension_medians"], threshold)
        if short is not None:
            reasons.append(f"median weighted score {_g(short)} is below the threshold {_g(threshold)}")
        if floor is not None:   # a score is 0 to 10 per dimension, so the floor is floor% of 10
            reasons += [f"dimension {d} median {_g(m)} is below the floor {_g(floor / 10)} ({_g(floor)}% of 10)"
                        for d, m in card["dimension_medians"].items() if m is not None and m < floor / 10]
        whole = any(r["independent"] and r["inspected"]["full_master"] for r in card["reviewers"])
        if not whole:
            reasons.append("no independent reviewer inspected the whole master: acceptance needs a scorecard from a "
                           "reviewer who took no part in making the film and went through the full master")
        else:                   # the same bar on the independent whole-master marks alone (24 December 2026)
            own = card["independent_medians"]
            reasons += [f"dimension {d} has no score from an independent reviewer of the whole master"
                        for d, m in own.items() if m is None and card["dimension_medians"][d] is not None]
            alone = _short_of(contract, own, threshold)
            if alone is not None and short is None:
                reasons.append(f"the independent whole-master score {_g(alone)} is below the "
                               f"threshold {_g(threshold)}; other marks do not lift it")
            if floor is not None:
                reasons += [f"dimension {d} independent median {_g(m)} is below the floor {_g(floor / 10)}"
                            for d, m in own.items()
                            if m is not None and m < floor / 10 <= card["dimension_medians"][d]]
        reasons += [f"not inspected by any reviewer: {item}" for item in card["not_inspected"]
                    if item not in card["unscored"] and not (item == "full_master" and not whole)]
    reasons += _budget_reasons(contract, entry)
    return {"verdict": "ACCEPTED" if not reasons else "REJECTED" if rejected else "ACCEPTANCE PENDING",
            "version": vid, "contract_version": contract["version"], "reasons": reasons, "score": card["median"],
            "threshold": threshold, "gates": gates,
            "tests": {"counts": summary["counts"],
                      "requirements": {rid: r["status"] for rid, r in summary["requirements"].items()},
                      "rejections": {xid: x["status"] for xid, x in summary["rejections"].items()},
                      "rejections_not_tested": [xid for xid, x in summary["rejections"].items()
                                                if x["status"] == "NOT TESTED"],
                      "negative_coverage": summary["negative_coverage"]},
            "open_defects": by_severity, "unscored": card["unscored"], "not_inspected": card["not_inspected"]}


def compare(root, a, b) -> dict:
    """Film version `b` against the earlier version `a`: the change of each dimension's median and of the weighted
    total, the defects of `a` that are fixed in `b`, the defects found after `a` up to `b`, the tests that regressed
    (PASS in `a`, not PASS in `b`, which includes not tested in `b`) and the tests that improved.

    A regression is a regressed test, a new critical or high defect that stands against `b`, or a lower weighted
    total. An improvement is an improved test, a fixed defect, a higher total or a higher dimension median. `b` is
    "superior" only with no regression and at least one improvement; with a regression it is "regressed"; otherwise
    "not superior"."""
    contract = governing(root)
    va, vb = version_entry(root, a)["version"], version_entry(root, b)["version"]
    na, nb = _vnum(va), _vnum(vb)
    if nb <= na:
        raise Refused(f"compare takes an earlier version and then a later version: {vb} is not later than {va}")
    card_a, card_b = score_summary(root, contract, va), score_summary(root, contract, vb)
    dimensions = {}
    for d in contract["scorecard"]["dimensions"]:
        ma, mb = card_a["dimension_medians"][d["id"]], card_b["dimension_medians"][d["id"]]
        dimensions[d["id"]] = {"a": ma, "b": mb, "delta": None if ma is None or mb is None else round(mb - ma, 4)}
    total = None if card_a["median"] is None or card_b["median"] is None else round(card_b["median"] - card_a["median"], 2)
    in_a = {t["test_id"]: t["result"] for t in tests(root, va)}
    in_b = {t["test_id"]: t["result"] for t in tests(root, vb)}
    regressed = sorted(t for t, r in in_a.items() if r == "PASS" and in_b.get(t) != "PASS")
    improved = sorted(t for t, r in in_a.items() if r != "PASS" and in_b.get(t) == "PASS")
    ledger = defects(root)
    fixed = [d["id"] for d in ledger if _open_at(d, na) and d["status"] == "fixed" and not _open_at(d, nb)]
    new = [d for d in ledger if na < _vnum(d["version"]) <= nb]
    regressions = ([f"test {t} was PASS in {va} and is {in_b.get(t, 'NOT TESTED')} in {vb}" for t in regressed]
                   + [f"new {d['severity']} defect {d['id']} in {vb}" for d in new
                      if _open_at(d, nb) and d["severity"] in ("critical", "high")]
                   + ([f"weighted score fell by {_g(-total)}"] if total is not None and total < 0 else []))
    improvements = ([f"test {t} is PASS in {vb}" for t in improved] + [f"defect {d} is fixed" for d in fixed]
                    + ([f"weighted score rose by {_g(total)}"] if total is not None and total > 0 else [])
                    + [f"dimension {d} rose by {_g(v['delta'])}" for d, v in dimensions.items()
                       if v["delta"] is not None and v["delta"] > 0])
    superior = not regressions and bool(improvements)
    return {"a": va, "b": vb, "dimensions": dimensions,
            "score": {"a": card_a["median"], "b": card_b["median"], "delta": total},
            "defects_fixed": fixed, "defects_new": [d["id"] for d in new], "tests_regressed": regressed,
            "tests_improved": improved, "regressions": regressions, "improvements": improvements,
            "superior": superior, "result": "superior" if superior else "regressed" if regressions else "not superior"}


# ---- traceability of skill enhancements ------------------------------------------------------------------------------

def _named_paths(text):
    """The path-like tokens of an evidence string: anything with a "/" in it, without the "::test" or "#anchor" tail
    and without closing punctuation."""
    for token in _TOKEN.findall(str(text)):
        token = token.rstrip(".")
        if "/" in token:
            yield token


def validate_traceability(doc, repo_root) -> list:
    """Every problem of a traceability file (schema eav.prove-traceability/1), [] when it holds. Each row ties one
    requirement to the files that implement it and to its evidence. An implementation path must exist under
    `repo_root`. "VERIFIED IN REAL PRODUCTION" needs an evidence string naming an existing path under production/;
    "VERIFIED THROUGH SEPARATE TESTING" one naming an existing file in a tests/ folder; "BLOCKED" and "FAILED" a
    result that says why. No status is inferred."""
    if not isinstance(doc, dict):
        return ["the traceability file is not a JSON object"]
    problems = []
    if doc.get("schema") != TRACE_SCHEMA:
        problems.append(f"schema is not {TRACE_SCHEMA}")
    rows = doc.get("rows")
    if not isinstance(rows, list) or not all(isinstance(r, dict) for r in rows):
        return problems + ["rows must be a list of objects"]
    if not rows:
        problems.append("the file has no row")
    for rid in _twice([r.get("id") for r in rows]):
        problems.append(f"row id {rid} is used twice")

    def exists(rel, want_file=False):
        full = None if Path(rel).is_absolute() else _under(repo_root, rel)
        return full is not None and (full.is_file() if want_file else full.exists())

    seen = []
    for row in rows:
        where = f"row {row.get('id')}"
        if row.get("id") in seen:
            continue                     # the duplicate is reported once, above
        seen.append(row.get("id"))
        if not _text(row.get("id")):
            problems.append("a row has no id")
        if not _text(row.get("requirement")):
            problems.append(f"{where}: the requirement is empty")
        implementation = row.get("implementation")
        if not _strings(implementation) or not implementation:
            problems.append(f"{where}: no implementation path")
        else:
            problems += [f"{where}: implementation path not found: {p}" for p in implementation if not exists(p)]
        evidence = row.get("evidence", [])
        if not _strings(evidence):
            problems.append(f"{where}: evidence must be a list of strings")
            evidence = []
        status = row.get("status")
        named = [p for e in evidence for p in _named_paths(e)]
        if status not in STATUSES:
            problems.append(f"{where}: status {status!r} is not one of the seven statuses")
        elif status == "VERIFIED IN REAL PRODUCTION":
            if not any(Path(p).parts[0] == "production" and exists(p) for p in named):
                problems.append(f"{where}: {status} needs evidence that names an existing path under production/")
        elif status == "VERIFIED THROUGH SEPARATE TESTING":
            if not any("tests" in Path(p).parts[:-1] and exists(p, want_file=True) for p in named):
                problems.append(f"{where}: {status} needs evidence that names an existing tests/ file")
        elif status in ("BLOCKED", "FAILED") and not _text(row.get("result")):
            problems.append(f"{where}: {status} needs a result that says why")
    return problems


def trace_results(root, doc, version=None) -> dict:
    """{row id: [text]} for the rows of a traceability file whose "requirement" names a requirement id of the title's
    governing contract: that requirement's test result for a film version (default: the latest registered one), with
    the approved deviations its tests relied on, as in "R-x PASS (2 approved deviations: D-01, D-02)". {} when the
    root has no frozen contract or no registered version; refused when the contract changed after its freeze."""
    if _latest_frozen(root) is None or not versions(root):
        return {}
    summary = test_summary(root, version or versions(root)[-1]["version"])
    out = {}
    for row in doc.get("rows", []) if isinstance(doc, dict) else []:
        if not isinstance(row, dict):
            continue
        named = [m.rstrip(".") for m in _RID_IN_TEXT.findall(str(row.get("requirement", "")))]
        labels = [f"{rid} {result_label(summary['requirements'][rid]['status'], summary['requirements'][rid]['deviations'])}"
                  for rid in dict.fromkeys(named) if rid in summary["requirements"]]
        if labels:
            out[row.get("id")] = labels
    return out


# ---- MEASURE ---------------------------------------------------------------------------------------------------------

def measure_plan_path(root) -> Path:
    return prove_dir(root) / "measure-plan.json"


def measure_path(root) -> Path:
    return prove_dir(root) / "measure.jsonl"


def measure_plan(root, version, hypotheses, now=None) -> dict:
    """Write the measurement plan for a film version before it is published: the fixed windows, the metric names and
    the hypotheses. Each hypothesis is {"id", "decision" (the production decision it is about), "metric" (one of
    METRICS), "direction" ("up" or "down"), "comparison" (what it is compared with)} and may carry
    "comparison_value", the number of that comparison. The plan is written once: the same hypotheses again return the
    plan on disk, anything else is refused, so a hypothesis cannot be written after its numbers are seen."""
    vid = version_entry(root, version)["version"]
    if not isinstance(hypotheses, list) or not hypotheses or not all(isinstance(h, dict) for h in hypotheses):
        raise Refused("the plan has no hypothesis: give a list of hypotheses")
    for hid in _twice([h.get("id") for h in hypotheses]):
        raise Refused(f"hypothesis id {hid} is used twice")
    for h in hypotheses:
        hid = _need(h.get("id"), "a hypothesis id")
        if not _text(h.get("decision")):
            raise Refused(f"hypothesis {hid} needs the production decision it is about")
        if h.get("metric") not in METRICS:
            raise Refused(f"hypothesis {hid}: metric {_one_of(h.get('metric'), METRICS)}")
        if h.get("direction") not in ("up", "down"):
            raise Refused(f"hypothesis {hid}: direction {h.get('direction')!r} is not up or down")
        if not _text(h.get("comparison")):
            raise Refused(f"hypothesis {hid} needs the comparison: what the number is compared with")
        if h.get("comparison_value") is not None and not _num(h["comparison_value"]):
            raise Refused(f"hypothesis {hid}: comparison_value {h['comparison_value']!r} is not a number")
    path = measure_plan_path(root)
    if path.is_file():
        plan = _load(path)
        if plan.get("version") == vid and plan.get("hypotheses") == hypotheses:
            return plan
        raise Refused(f"{path} is written already (for {plan.get('version')}) and is not rewritten: the hypotheses are "
                      "fixed before publication")
    plan = {"schema": MEASURE_SCHEMA, "version": vid, "windows": list(WINDOWS), "metrics": list(METRICS),
            "hypotheses": hypotheses, "written_at": _at(now)}
    _write(path, plan)
    return plan


def _plan_for(root, vid):
    path = measure_plan_path(root)
    plan = _load(path) if path.is_file() else None
    return plan if isinstance(plan, dict) and plan.get("version") == vid else None


def measure_record(root, version, window, metrics, source, by, now=None) -> dict:
    """Append one observation of a published version: the metrics read at one window, and the source they were read
    from (for example the name of the YouTube Studio export file). The plan must be written first."""
    vid = version_entry(root, version)["version"]
    if _plan_for(root, vid) is None:
        raise Refused(f"no measure plan is written for {vid}: write the hypotheses first (measure-plan), then record")
    if window not in WINDOWS:
        raise Refused(f"window {_one_of(window, WINDOWS)}")
    if not isinstance(metrics, dict) or not metrics:
        raise Refused("the observation has no metric")
    for name, value in metrics.items():
        if name not in METRICS:
            raise Refused(f"metric {_one_of(name, METRICS)}")
        if not _num(value) or value < 0:
            raise Refused(f"metric {name}: {value!r} is not a number that is not negative")
    if not _text(source):
        raise Refused("an observation needs the source it was read from (for example the export file's name)")
    by = _need(by, "who recorded the observation (by)")
    return _append(measure_path(root), {"version": vid, "window": window, "metrics": dict(metrics),
                                        "source": source.strip(), "by": by, "at": _at(now)})


def measure_verdict(root, version, min_videos=10, videos_published=0) -> dict:
    """What the publication data says so far. "commercial" is "PENDING" until a 28d observation is recorded and at
    least `min_videos` videos are published; the reasons then say exactly what is missing. After that it is "EVIDENCE
    AVAILABLE": each hypothesis with the number observed at 28d and, when the plan gave a comparison value, whether
    the number is up or down against it. That is an observation of one film. It is not a finding about cause and it
    is never reported as an achievement."""
    vid = version_entry(root, version)["version"]
    plan = _plan_for(root, vid)
    rows = [r for r in _rows(measure_path(root)) if r.get("version") == vid]
    observed = {}
    for row in rows:
        observed.setdefault(row["window"], {}).update(row["metrics"])
    reasons = []
    if plan is None:
        reasons.append(f"no measure plan is written for {vid}")
    if VERDICT_WINDOW not in observed:
        longest = [w for w in WINDOWS if w in observed]
        reasons.append(f"no {VERDICT_WINDOW} observation is recorded"
                       + (f" (the longest window recorded is {longest[-1]})" if longest else ""))
    if videos_published < min_videos:
        reasons.append(f"{videos_published} of {min_videos} videos are published")
    out = {"commercial": "PENDING" if reasons else "EVIDENCE AVAILABLE", "version": vid, "reasons": reasons,
           "observations": len(rows), "observed": {w: observed[w] for w in WINDOWS if w in observed},
           "note": "Observed numbers of one film; no causal claim is made from them."}
    if reasons:
        return out
    at_window, hypotheses = observed[VERDICT_WINDOW], []
    for h in plan["hypotheses"]:
        value, against = at_window.get(h["metric"]), h.get("comparison_value")
        if value is None:
            outcome = "not observed"
        elif against is None:
            outcome = "no comparison value"
        else:
            outcome = "up" if value > against else "down" if value < against else "equal"
        hypotheses.append({"id": h["id"], "decision": h["decision"], "metric": h["metric"],
                           "direction": h["direction"], "comparison": h["comparison"], "comparison_value": against,
                           "window": VERDICT_WINDOW, "observed": value, "outcome": outcome,
                           "matches_direction": outcome == h["direction"] if outcome in ("up", "down", "equal") else None})
    out["hypotheses"] = hypotheses
    return out


# ---- report ----------------------------------------------------------------------------------------------------------

# ---------------------------------------------------------------- exact text against the edition
_SRT_CUE = re.compile(r"(\d\d):(\d\d):(\d\d)[,.](\d\d\d) --> (\d\d):(\d\d):(\d\d)[,.](\d\d\d)[^\n]*\n(.*?)(?:\n[ \t]*\n|\Z)", re.S)


def letters(text) -> str:
    """The letters, marks and digits of a text in NFC: what is compared. Spacing and punctuation are not, since a
    caption line breaks and punctuates where the edition's paragraph does not."""
    return "".join(ch for ch in unicodedata.normalize("NFC", text) if unicodedata.category(ch)[0] in "LMN")


def edition_text(doc) -> str:
    """The reading text of a source document: every paragraph of every unit, in order."""
    try:
        return "".join(p["text"] for u in doc["units"] for p in u["paragraphs"])
    except (KeyError, TypeError):
        raise Refused("the edition has no units[].paragraphs[].text: give the title's source.json or a text file") from None


def caption_text(srt, start=None, end=None) -> str:
    """The text of the cues of an SRT or VTT sidecar that begin inside [start, end] seconds, in order."""
    out = []
    for m in _SRT_CUE.finditer(srt.replace("\r\n", "\n")):
        h, mi, sec, ms = (int(x) for x in m.groups()[:4])
        t = h * 3600 + mi * 60 + sec + ms / 1000
        if (start is None or t >= start) and (end is None or t <= end):
            out.append(m.group(9).replace("\n", " "))
    return " ".join(out)


def _places(text, form) -> list:
    """Every position at which `form` stands in `text`, overlapping ones included."""
    out, at = [], text.find(form)
    while at != -1:
        out.append(at)
        at = text.find(form, at + 1)
    return out


def _differences(made, spoken) -> list:
    """The stretches in which two letter strings differ, as (start and end in `made`, start and end in `spoken`)."""
    return [(i1, i2, j1, j2) for tag, i1, i2, j1, j2 in
            difflib.SequenceMatcher(None, made, spoken, autojunk=False).get_opcodes() if tag != "equal"]


def exact_text(edition, spoken, deviations=()) -> dict:
    """Compare what is spoken (or captioned) with the edition, letter for letter. The only differences allowed are the
    contract's approved deviations, each exactly as approved, each present and each at its one place: PASS means the
    spoken text equals the edition with every approved deviation made once, where its edition text stands.

    A deviation is placed by the letters it replaces, so one the code cannot place is refused, never guessed at. Each
    of these is an entry in "deviation_problems" and fails the comparison whatever the spoken text is:
      - its edition text has no letter or digit, so it could go anywhere;
      - its edition text stands more than once in the edition, so the place is not known (write it with more of the
        neighbouring words, in a new contract version, until it stands once);
      - it overlaps another deviation in the edition, so one could be credited for the other;
      - its id is used twice.
    A deviation whose edition text is not in the edition at all cannot have been made and is listed as missing. One
    whose two forms have the same letters changes nothing that is compared and is left out.

    Returns {"result": "PASS"|"FAIL", "edition_letters", "spoken_letters", "approved_found", "approved_missing",
    "other_differences", "deviation_problems"}. A deviation that is refused is listed under "approved_missing" too."""
    a, b = letters(edition), letters(spoken)
    listed = [(d.get("id"), letters(d.get("edition") or d.get("expected") or ""),
               letters(d.get("spoken") or d.get("actual") or "")) for d in deviations or ()]
    listed = [d for d in listed if d[1] != d[2]]
    twice = _twice([did for did, _, _ in listed])
    problems = [f"approved deviation id {did} is used twice" for did in twice]
    placed = []                                   # (position in the edition, id, edition form, spoken form)
    for did, ed, sp in listed:
        if did in twice:
            continue
        if not ed:
            problems.append(f"approved deviation {did}: the text asked for has no letter or digit, so nothing says "
                            "where the delivered text goes")
            continue
        at = _places(a, ed)
        if len(at) > 1:
            problems.append(f"approved deviation {did}: its edition text occurs {len(at)} times in the edition, so "
                            "its place is not known; approve it with more of the neighbouring words until it occurs "
                            "once")
        elif at:
            placed.append((at[0], did, ed, sp))
    placed.sort(key=lambda t: t[0])
    clash, end, last = [], -1, None
    for p, did, ed, _ in placed:
        if p < end:
            problems.append(f"approved deviations {last} and {did} overlap in the edition")
            clash += [last, did]
        if p + len(ed) > end:
            end, last = p + len(ed), did
    placed = [t for t in placed if t[1] not in clash]

    def made_with(chosen) -> str:
        text = a
        for p, _, ed, sp in reversed([t for t in placed if t[1] in chosen]):
            text = text[:p] + sp + text[p + len(ed):]
        return text

    found = [did for _, did, _, _ in placed]
    made = made_with(found)
    if made != b:
        # Not the expected text. For the record, say which deviations stand in the spoken text as approved: one is
        # found when no difference lies in the place [q, r) its spoken form has in the expected text (for an approved
        # omission, which has no letters there, when no difference lies at that point).
        differ, shift, untouched = _differences(made, b), 0, []
        for p, did, ed, sp in placed:
            q, r = p + shift, p + shift + len(sp)
            shift += len(sp) - len(ed)
            if not any((i1 < r and i2 > q) or (q == r and i1 <= q <= i2) for i1, i2, _, _ in differ):
                untouched.append(did)
        found = untouched
        made = made_with(found)
    other = [{"edition": made[i1:i2], "spoken": b[j1:j2], "near": b[max(0, j1 - 12):j2 + 12]}
             for i1, i2, j1, j2 in (_differences(made, b) if made != b else [])]
    missing = list(dict.fromkeys(did for did, _, _ in listed if did not in found))
    return {"result": "PASS" if not other and not missing and not problems else "FAIL", "edition_letters": len(a),
            "spoken_letters": len(b), "approved_found": sorted(found, key=str), "approved_missing": missing,
            "other_differences": other, "deviation_problems": problems}


def one_letter_removed(text) -> str:
    """The text with the letter at its middle removed: the known-bad input of the exact-text negative test."""
    at = [i for i, ch in enumerate(text) if unicodedata.category(ch)[0] == "L"]
    if not at:
        raise Refused("the spoken text has no letter to remove for the negative test")
    i = at[len(at) // 2]
    return text[:i] + text[i + 1:]


TEST_TABLE_HEADER = "TEST ID | REQUIREMENT | EXPECTED RESULT | ACTUAL RESULT | EVIDENCE | PASS/FAIL/NOT TESTED"


def _cell(value) -> str:
    text = "" if value is None else str(value)
    return " ".join(text.replace("|", "\\|").split())


def _clock(seconds) -> str:
    if not _num(seconds):
        return "-"
    whole = int(seconds)
    return f"{whole // 60:02d}:{whole % 60:02d}" + (f"{seconds - whole:.2f}"[1:] if seconds != whole else "")


def report(root, version) -> str:
    """The acceptance report of one film version as markdown: the contract, the versions, the test table, the defects
    by timestamp, the scores, the gates, the verdict with its reasons and what was not inspected. It reads the
    ledgers and writes nothing; the same ledgers give the same text."""
    result = verdict(root, version)
    contract = governing(root)
    vid = result["version"]
    summary = test_summary(root, vid)
    card = score_summary(root, contract, vid)
    frozen = contract["frozen"]
    lines = [f"# PROVE report: {contract['title']}, film {vid}", "",
             "## Contract", "",
             f"- Contract v{contract['version']}, sha256 `{frozen['sha256']}`, frozen by {frozen['by']} at {frozen['at']}.",
             f"- Production prompt: {_cell(contract['production_prompt'])}",
             f"- {len(contract['requirements'])} requirement(s), "
             f"{sum(1 for r in contract['requirements'] if r['mandatory'])} mandatory; "
             f"{len(contract.get('rejection_criteria', []))} rejection criterion(s); {len(contract['gates'])} gate(s); "
             f"score threshold {_g(contract['scorecard']['threshold'])} of 100"
             + (f", every dimension at least {_g(contract['scorecard']['dimension_floor_pct'])}% of its maximum"
                if "dimension_floor_pct" in contract["scorecard"] else "") + "."]
    if contract.get("supersedes"):
        s = contract["supersedes"]
        lines.append(f"- Supersedes contract v{s['version']} (`{s['sha256']}`): {_cell(s['reason'])} ({s['by']}, {s['at']}).")
    for item in frozen.get("relaxations", []):
        lines.append(f"- Relaxation against the earlier contract: {item}.")
    if frozen.get("owner_quote"):
        lines.append(f"- The owner's words for the relaxation: \"{_cell(frozen['owner_quote'])}\"")
    for r in contract["requirements"]:
        for d in r.get("approved_deviations", []):
            lines.append(f"- {r['id']} approved deviation {d['id']}" + (f" ({_cell(d['unit'])})" if d.get("unit") else "")
                         + f": \"{_cell(d.get('edition') or d.get('expected'))}\" is delivered as "
                         f"\"{_cell(d.get('spoken') or d.get('actual'))}\"; approved by {d['approved_by']} on "
                         f"{_cell(d.get('approved_at'))}; {_cell(d['evidence'])}.")
    lines += ["", "## Versions", ""]
    for v in versions(root):
        under = "predates the contract" if v["predates_contract"] else f"contract v{v['contract_version']}"
        lines.append(f"- {v['version']}{' (baseline)' if v['version'] == 'v1' else ''}: sha256 `{v['film_sha256']}`, "
                     f"{_g(v['duration_s']) + ' s' if _num(v['duration_s']) else 'duration not recorded'}, registered "
                     f"by {v['by']} at {v['registered_at']}, {under}"
                     + (f", spend {json.dumps(v['spend'], sort_keys=True)}" if v["spend"] else "")
                     + (f". {_cell(v['note'])}" if v["note"] else ""))
    lines += ["", "## Tests", "",
              f"PASS {summary['counts']['PASS']}, FAIL {summary['counts']['FAIL']}, NOT TESTED "
              f"{summary['counts']['NOT TESTED']} of {sum(summary['counts'].values())} requirement(s) and rejection "
              "criterion(s). A requirement with no test is NOT TESTED.", "",
              TEST_TABLE_HEADER, "--- | --- | --- | --- | --- | ---"]
    for t in summary["tests"]:
        lines.append(" | ".join(_cell(x) for x in (t["test_id"] + (" (negative)" if t.get("negative") else ""),
                                                   t["requirement"], t["expected"], t["actual"], t["evidence"],
                                                   result_label(t["result"], t.get("deviations")))))
    everything = list(summary["requirements"].items()) + list(summary["rejections"].items())
    for rid, item in everything:
        if not item["tests"]:
            lines.append(f"(no test) | {rid} |  |  |  | NOT TESTED")
    lines += ["", "Per requirement: " + "; ".join(
        f"{rid} {result_label(item['status'], item.get('deviations'))}" + (" (mandatory)" if item.get("mandatory") else "")
        for rid, item in everything) + ".",
              "Negative tests passed, per area with a mandatory requirement: "
              + ("; ".join(f"{a} {'yes' if ok else 'no'}" for a, ok in summary["negative_coverage"].items()) or "none")
              + ".", "", "## Defects by timestamp", ""]
    number = _vnum(vid)
    ledger = sorted((d for d in defects(root) if _vnum(d["version"]) <= number),
                    key=lambda d: (d["t_start"] is None, d["t_start"] or 0, d["id"]))
    for d in ledger:
        span = f"{_clock(d['t_start'])}-{_clock(d['t_end'])}" if d["t_start"] is not None else "no timestamp"
        state = "stands against this version" if _open_at(d, number) else "does not stand against this version"
        resolution = d["resolution"] or {}
        detail = ", ".join(f"{k} {resolution[k]}" for k in ("fixed_in", "evidence", "reason", "duplicate_of", "owner_quote")
                           if resolution.get(k))
        lines.append(f"- {span} {d['id']} [{d['severity']}, {d['modality']}, found in {d['version']}"
                     + (f", scene {d['scene']}" if d["scene"] else "") + f"] {_cell(d['description'])} Root cause: "
                     f"{d['root_cause']}{', systemic' if d['systemic'] else ''}. Status: {d['status']} ({state})"
                     + (f"; {_cell(detail)}" if detail else "") + ".")
    if not ledger:
        lines.append("- No defect is recorded. That is a statement about the ledger, not about the film.")
    lines += ["", "## Scores", ""]
    for r in card["reviewers"]:
        seen = r["inspected"]
        lines.append(f"- {r['reviewer']} ({'independent' if r['independent'] else 'not independent'}): "
                     f"{_g(r['score']) if r['score'] is not None else 'no total (a dimension is not scored)'}; "
                     f"{seen['frames']} frame(s), audio {'heard' if seen['audio_heard'] else 'not heard'}, "
                     f"{'whole master' if seen['full_master'] else 'not the whole master'}.")
    if not card["reviewers"]:
        lines.append("- No reviewer score is recorded.")
    lines.append("- Dimension medians: " + "; ".join(
        f"{d} {_g(m) if m is not None else 'not scored'}" for d, m in card["dimension_medians"].items()) + ".")
    lines.append(f"- Weighted total of the dimension medians: "
                 f"{_g(card['median']) if card['median'] is not None else 'none'}; threshold "
                 f"{_g(result['threshold'])}; {card['independent_reviewers']} independent reviewer(s).")
    lines += ["", "## Gates", ""]
    for gid, g in result["gates"].items():
        lines.append(f"- {gid} ({g['name']}{', owner only' if g['owner_only'] else ''}): "
                     + (f"{'satisfied' if g['satisfied'] else 'not satisfied'}, {_cell(g['evidence'])} ({g['by']}, {g['at']})"
                        if g["at"] else "not satisfied, no record") + ".")
    lines += ["", "## Verdict", "", f"**{result['verdict']}** for film {vid} against contract v{contract['version']}.", ""]
    lines += [f"- {reason}" for reason in result["reasons"]] or ["- Every condition of the contract holds."]
    for xid in result["tests"]["rejections_not_tested"]:
        lines.append(f"- Note: rejection criterion {xid} is NOT TESTED.")
    lines += ["", "This verdict is about this film against this contract. It is not a statement about the pipeline "
              "that made it, and it does not predict how an audience will respond.", "", "## Not inspected", ""]
    lines += [f"- {item}" for item in card["not_inspected"]] or ["- Nothing is listed as not inspected."]
    for r in card["reviewers"]:
        own = [i for i in r["inspected"]["not_inspected"] if i not in card["not_inspected"]]
        if own:
            lines.append(f"- By {r['reviewer']} only: {', '.join(own)}.")
    return "\n".join(lines) + "\n"
