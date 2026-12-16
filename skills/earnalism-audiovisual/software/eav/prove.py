"""PROVE and MEASURE: the production acceptance protocol (references/prove.md).

PROVE decides whether one version of a title's film is accepted against a contract that was written and frozen before
the film was judged. MEASURE records what was observed after publication against hypotheses written before it. Every
file lives under `<title root>/prove/`:

  contract-v<N>.json   the acceptance contract (schema eav.prove-contract/1). A draft until `freeze` writes its
                       "frozen" block with the sha256 of the rest of the document; after that it is not edited. A
                       change is a new version (`new_version`), and a new version that lowers a standard is frozen only
                       with the owner's own words, which are recorded beside the list of what was lowered.
  versions.json        the film versions v1, v2, ... in order, each with its sha256; an entry is never changed.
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
from pathlib import Path

CONTRACT_SCHEMA = "eav.prove-contract/1"
VERSIONS_SCHEMA = "eav.prove-versions/1"
TRACE_SCHEMA = "eav.prove-traceability/1"
MEASURE_SCHEMA = "eav.measure-plan/1"

AREAS = ("audience", "story", "fact", "visual", "consistency", "animation", "narration", "sound", "captions",
         "accessibility", "platform", "rights", "integrity", "resilience", "cost")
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
    ("human", "Human viewer acceptance", True),
)
BUDGET_KEYS = ("iterations_max", "colab_cu_max", "modal_usd_max", "hosted_credits_max", "wall_hours_max")
# A version's recorded spend, and the budget figure each key is held against.
SPEND_KEYS = {"iterations": "iterations_max", "colab_cu": "colab_cu_max", "modal_usd": "modal_usd_max",
              "hosted_credits": "hosted_credits_max", "wall_hours": "wall_hours_max"}
CONTRACT_KEYS = ("schema", "version", "title", "production_prompt", "audience", "promise", "journey", "requirements",
                 "rejection_criteria", "scenes", "scorecard", "gates", "budget", "notes", "supersedes", "frozen")
REQUIREMENT_KEYS = ("id", "area", "text", "kind", "mandatory", "threshold", "procedure", "approved_deviations")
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


def _evidence_problem(root, evidence):
    """None when the evidence is acceptable. Words (anything with a space) and links are taken as given. A single
    token that looks like a file path (it has a "/" or ends in a dot extension; a "#anchor" is allowed after it) must
    exist: under the root when it is relative."""
    ev = _text(evidence)
    if not ev:
        return "the evidence is empty"
    if any(c.isspace() for c in ev) or "://" in ev:
        return None
    path = ev.split("#", 1)[0]
    if not path or not ("/" in path or _EXT.search(path)):
        return None
    if Path(path).is_absolute():
        return None if Path(path).exists() else f"evidence not found: {ev}"
    full = _under(root, path)
    if full is None:
        return f"evidence not found under the root: {ev} leaves {root}"
    return None if full.exists() else f"evidence not found: {ev} is not under {root}"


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


def skeleton(title, production_prompt) -> dict:
    """An unfrozen contract v1 with the default scorecard and gates and nothing else decided: no requirement, the
    smallest budget. It does not validate until requirements are written."""
    return {"schema": CONTRACT_SCHEMA, "version": 1, "title": title, "production_prompt": production_prompt,
            "audience": {}, "promise": "", "journey": [], "requirements": [], "rejection_criteria": [], "scenes": [],
            "scorecard": {"threshold": DEFAULT_THRESHOLD,
                          "dimensions": [{"id": i, "name": n, "weight": w} for i, n, w in DEFAULT_DIMENSIONS]},
            "gates": [{"id": i, "name": n, "owner_only": o} for i, n, o in DEFAULT_GATES],
            "budget": {"iterations_max": 1, "colab_cu_max": 0, "modal_usd_max": 0, "hosted_credits_max": 0,
                       "wall_hours_max": 0},
            "frozen": None}


def init_contract(root, title, production_prompt) -> Path:
    """Write the skeleton as contract-v1.json. Refused when the title has a contract already."""
    if contract_versions(root):
        raise Refused(f"{prove_dir(root)} holds a contract already: a contract is not written over; a change after "
                      "the freeze is a new version (prove-new-version)")
    path = contract_path(root, 1)
    _write(path, skeleton(_need(title, "the title"), _need(production_prompt, "the production prompt")))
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
    return problems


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
    for key in ("journey", "notes"):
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
        if r.get("area") not in AREAS:
            problems.append(f"{where}: area {_one_of(r.get('area'), AREAS)}")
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


def validate_supersession(old, new) -> list:
    """Every way contract `new` asks for less than contract `old`, each naming the id: a lower threshold, a mandatory
    requirement removed or no longer mandatory, a rejection criterion or a gate removed, a gate that stops being the
    owner's, a budget figure raised. [] when no standard drops."""
    problems = []
    was, now = old["scorecard"]["threshold"], new["scorecard"]["threshold"]
    if now < was:
        problems.append(f"scorecard threshold lowered from {_g(was)} to {_g(now)}")
    kept = {r.get("id"): r for r in new.get("requirements", [])}
    for r in old.get("requirements", []):
        if not r.get("mandatory"):
            continue
        if r["id"] not in kept:
            problems.append(f"mandatory requirement {r['id']} removed")
        elif not kept[r["id"]].get("mandatory"):
            problems.append(f"mandatory requirement {r['id']} turned non-mandatory")
    kept = {x.get("id") for x in new.get("rejection_criteria", [])}
    for x in old.get("rejection_criteria", []):
        if x["id"] not in kept:
            problems.append(f"rejection criterion {x['id']} removed")
    kept = {g.get("id"): g for g in new.get("gates", [])}
    for g in old.get("gates", []):
        if g["id"] not in kept:
            problems.append(f"gate {g['id']} removed")
        elif g.get("owner_only") and not kept[g["id"]].get("owner_only"):
            problems.append(f"gate {g['id']} is no longer owner-only")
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
    written at the freeze, every contract it supersedes must be unchanged too, and a standard it lowers must carry the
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
    """What a contract document asks less of than the contract it supersedes; [] for a first version."""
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


def freeze(root, version=None, by=None, now=None, owner_quote=None) -> dict:
    """Freeze a draft contract: validate it, then write its "frozen" block {at, by, sha256}. Refused when it is frozen
    already or not valid. A contract that supersedes another and asks for less (validate_supersession) is refused
    unless `owner_quote` holds the owner's own words; they are then recorded with the list under "frozen" as
    "relaxations" and "owner_quote"."""
    if version is None:
        on_disk = contract_versions(root)
        version = on_disk[-1] if on_disk else None
    doc = load_contract(root, version)
    if doc.get("frozen"):
        raise Refused(f"contract v{version} is frozen already: a frozen contract is not changed; a change is a new "
                      "version (prove-new-version)")
    problems = validate_contract(doc)
    if doc.get("version") != version:
        problems.append(f"the file contract-v{version}.json says it is version {doc.get('version')!r}")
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
        lowered = validate_supersession(old, doc)
        if lowered:
            if not _text(owner_quote):
                raise Refused(f"contract v{version} relaxes v{version - 1}: " + "; ".join(lowered) + ". Only the "
                              "owner's own words (owner_quote) allow a relaxation; nobody else relaxes a contract")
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
    it or a contract it supersedes changed after its freeze, or when a film version was registered under a later
    contract that is not frozen now."""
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
    from disk. `spend` holds the acceptance run's cumulative spend up to this version, by the keys of SPEND_KEYS. A
    version needs a frozen contract unless `predates_contract` says the film was made before one was written."""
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
        contract_version = None
    else:
        contract_version = governing(root)["version"]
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
             "predates_contract": bool(predates_contract), "manifest": listed, "spend": spend, "note": note or ""}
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
    rejection ids, the version registered. PASS and FAIL need what was actually seen and the evidence; an evidence
    that is a file path must exist. NOT TESTED needs the reason in `actual`. `negative` marks a test that gave the
    check a known-bad input: it passes when the check rejected it. `deviations` names the approved deviations of the
    requirement that the result relied on; an id the frozen contract does not list for that requirement is refused,
    so a difference nobody approved cannot be passed as one."""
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
        problem = _evidence_problem(root, evidence)
        if problem:
            raise Refused(f"{test_id}: {problem}")
    row = {"test_id": test_id, "requirement": requirement, "version": vid, "expected": expected, "actual": actual,
           "evidence": evidence or "", "result": result, "negative": bool(negative), "by": by, "at": _at(now)}
    if relied:
        row["deviations"] = relied
    return _append(tests_path(root), row)


def _status(rows) -> str:
    """PASS when there is at least one test and every latest row is PASS; FAIL when any is FAIL; else NOT TESTED."""
    results = [r.get("result") for r in rows]
    if "FAIL" in results:
        return "FAIL"
    return "PASS" if results and all(r == "PASS" for r in results) else "NOT TESTED"


def test_summary(root, version) -> dict:
    """The state of every requirement and rejection criterion of the governing contract for one film version. A
    requirement with no test row is NOT TESTED. Each requirement also carries the approved deviations the contract
    lists for it and the ones its latest test rows relied on. `negative_coverage` says, for each area that has a
    mandatory requirement, whether at least one negative test of that area passed."""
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


def resolve_defect(root, defect_id, status, resolution, by, now=None, owner_quote=None) -> dict:
    """Append a new row for an existing defect with its new status; the earlier rows stay. "fixed" needs a resolution
    {"fixed_in": a registered version later than the one the defect was found in, "evidence": not empty,
    "regression_checked": true}. "accepted" and "wontfix" need {"reason"}, and for a critical defect the owner's own
    words in `owner_quote`. "open" opens it again."""
    current = {d["id"]: d for d in defects(root)}.get(defect_id)
    if current is None:
        raise Refused(f"{defect_id} is not in the defect ledger {defects_path(root)}")
    if status not in DEFECT_STATUSES:
        raise Refused(f"status {_one_of(status, DEFECT_STATUSES)}")
    by = _need(by, "who resolves the defect (by)")
    resolution = dict(resolution or {})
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
        if current["severity"] == "critical" and not _text(owner_quote):
            raise Refused(f"{defect_id} is critical: only the owner, in the owner's own words (owner_quote), leaves a "
                          f"critical defect {status}")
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


def _weighted(contract, values):
    """The 0-100 total of {dimension id: 0-10 score}: the sum of weight * score / 10. None when a score is missing."""
    dims = contract["scorecard"]["dimensions"]
    if any(values.get(d["id"]) is None for d in dims):
        return None
    return round(sum(d["weight"] * values[d["id"]] / 10 for d in dims), 2)


def score_summary(root, contract, version) -> dict:
    """The scorecards of one film version against a contract's dimensions:

    reviewers           each reviewer's own weighted total (None when the reviewer left a dimension null)
    dimension_medians   per dimension, the median over the reviewers who scored it (None when nobody did)
    unscored            the dimensions nobody scored
    median              the weighted 0-100 total of the dimension medians; None while any dimension is unscored
    not_inspected       what no reviewer inspected: "visual" (no frame read), "audio" (nobody heard it), "full_master"
                        (nobody went through the whole master), and every item all reviewers list as not inspected"""
    vid = "v1" if version == "baseline" else version
    rows = scores(root, vid)
    dims = [d["id"] for d in contract["scorecard"]["dimensions"]]
    medians = {d: _median([r["scores"][d] for r in rows if r["scores"].get(d) is not None]) for d in dims}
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
            "independent_reviewers": sum(1 for r in rows if r["independent"]),
            "dimension_medians": medians, "unscored": [d for d in dims if medians[d] is None],
            "not_inspected": missing}


# ---- gates -----------------------------------------------------------------------------------------------------------

def gates_path(root) -> Path:
    return prove_dir(root) / "gates.jsonl"


def record_gate(root, gate, version, satisfied, evidence, by, owner_quote=None, now=None) -> dict:
    """Append one gate record. Evidence is always needed. A gate the contract marks owner_only is recorded as
    satisfied only with the owner's own words in `owner_quote`; no reviewer and no tool satisfies it."""
    contract = governing(root)
    vid = version_entry(root, version)["version"]
    known = {g["id"]: g for g in contract["gates"]}
    if gate not in known:
        raise Refused(f"gate {gate} is not a gate of contract v{contract['version']} ({', '.join(known)})")
    if not isinstance(satisfied, bool):
        raise Refused("satisfied must be true or false")
    by = _need(by, "who records the gate (by)")
    if satisfied and known[gate]["owner_only"] and not _text(owner_quote):
        raise Refused(f"gate {gate} ({known[gate]['name']}) is the owner's: only the owner, in the owner's own words "
                      "(owner_quote), satisfies it")
    if not _text(evidence):
        raise Refused(f"gate {gate} needs the evidence: a file under the root, or what was inspected")
    problem = _evidence_problem(root, evidence)
    if problem:
        raise Refused(f"gate {gate}: {problem}")
    return _append(gates_path(root), {"gate": gate, "version": vid, "satisfied": satisfied, "evidence": evidence,
                                      "by": by, "owner_quote": owner_quote.strip() if _text(owner_quote) else None,
                                      "at": _at(now)})


def gate_status(root, contract, version) -> dict:
    """Each gate of the contract for one film version, from its latest record; a gate with no record is not
    satisfied."""
    vid = "v1" if version == "baseline" else version
    latest = {}
    for row in _rows(gates_path(root)):
        if row.get("version") == vid:
            latest[row.get("gate")] = row
    out = {}
    for g in contract["gates"]:
        row = latest.get(g["id"])
        out[g["id"]] = {"name": g["name"], "owner_only": g["owner_only"],
                        "satisfied": bool(row and row.get("satisfied") is True
                                          and (not g["owner_only"] or _text(row.get("owner_quote")))),
                        "evidence": row.get("evidence") if row else None, "by": row.get("by") if row else None,
                        "at": row.get("at") if row else None}
    return out


# ---- verdict and comparison ------------------------------------------------------------------------------------------

def _over_budget(contract, entry) -> list:
    out = []
    for key, value in (entry.get("spend") or {}).items():
        cap = contract["budget"].get(SPEND_KEYS.get(key))
        if _num(value) and _num(cap) and value > cap:
            out.append(f"spend {key} {_g(value)} is over the budget {SPEND_KEYS[key]} {_g(cap)}")
    return out


def verdict(root, version) -> dict:
    """The acceptance verdict of one film version against the governing contract.

    ACCEPTED only when all of these hold: the contract is frozen and unchanged (otherwise this is refused); every
    gate's latest record is satisfied; no mandatory requirement is FAIL or NOT TESTED; no rejection criterion has a
    FAIL test; no critical or high defect stands against the version; every scorecard dimension has a score and the
    weighted total of the dimension medians is at least the threshold; the recorded spend is within the budget.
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
    if not card["reviewers"]:
        reasons.append("no reviewer score is recorded")
    else:
        reasons += [f"dimension {d} has no score: no reviewer inspected it" for d in card["unscored"]]
        if card["median"] is not None and card["median"] < threshold:
            reasons.append(f"median weighted score {_g(card['median'])} is below the threshold {_g(threshold)}")
    reasons += _over_budget(contract, entry)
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


def exact_text(edition, spoken, deviations=()) -> dict:
    """Compare what is spoken (or captioned) with the edition, letter for letter. The only differences allowed are the
    contract's approved deviations, each exactly as approved and each present: the edition with those changes made at
    the places the two texts differ must equal the spoken text. A difference no deviation explains, an approved
    deviation that is not there, or one applied anywhere else fails. Returns {"result": "PASS"|"FAIL", "edition_letters",
    "spoken_letters", "approved_found", "approved_missing", "other_differences"}."""
    a, b = letters(edition), letters(spoken)
    allowed = []
    for d in deviations or ():
        ed, sp = letters(d.get("edition") or d.get("expected") or ""), letters(d.get("spoken") or d.get("actual") or "")
        if ed != sp:
            allowed.append((d.get("id"), ed, sp))
    blocks = [(i1, i2, j1, j2) for tag, i1, i2, j1, j2 in
              difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes() if tag != "equal"]
    places = {}                                   # (deviation id, position in the edition) -> (edition form, spoken form)
    for i1, i2, j1, j2 in blocks:
        hit = None
        for did, ed, sp in allowed:
            for p in range(max(0, i2 - len(ed)), i1 + 1):          # every place the edition form could cover the block
                q = j1 - (i1 - p)
                if a[p:p + len(ed)] == ed and q >= 0 and b[q:q + len(sp)] == sp and a[p:i1] == b[q:j1] \
                        and not any(k[0] == did and k[1] != p for k in places):
                    hit = (did, p, ed, sp)
                    break
            if hit:
                break
        if hit:
            places[hit[:2]] = hit[2:]
    made = a
    for (did, p), (ed, sp) in sorted(places.items(), key=lambda kv: -kv[0][1]):
        made = made[:p] + sp + made[p + len(ed):]
    other = [{"edition": made[i1:i2], "spoken": b[j1:j2], "near": b[max(0, j1 - 12):j2 + 12]}
             for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(None, made, b, autojunk=False).get_opcodes()
             if tag != "equal"]
    found = sorted({did for did, _ in places})
    missing = [did for did, _, _ in allowed if did not in found]
    return {"result": "PASS" if not other and not missing else "FAIL", "edition_letters": len(a),
            "spoken_letters": len(b), "approved_found": found, "approved_missing": missing,
            "other_differences": other}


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
             f"score threshold {_g(contract['scorecard']['threshold'])} of 100."]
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
        detail = ", ".join(f"{k} {resolution[k]}" for k in ("fixed_in", "evidence", "reason", "owner_quote") if resolution.get(k))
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
