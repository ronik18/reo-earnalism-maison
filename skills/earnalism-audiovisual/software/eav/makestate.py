"""`make/state.json` (schema eav.make-state/1): the projection `eav make` writes each run and the P2/P3 builders read.

The record is the source of every gate; this file is never trusted to pass one. Builders write only through
`set_input`. No record access and no I/O beyond `<root>/make/`."""
import copy
import json
import os
import re
import tempfile
from pathlib import Path, PurePosixPath

from .record import sha256_file

SCHEMA = "eav.make-state/1"
STAGES = ("source", "init", "plan", "quote", "narration", "voice_listen", "film", "watch", "publish")
GATES = ("G1", "G2", "G3", "G4", "G5", "G6")
GATE_STAGE = {"G1": "source", "G2": "quote", "G3": "voice_listen", "G4": "film", "G5": "watch", "G6": "publish"}
INPUT_SLOTS = ("treatment", "style_pack", "cast", "score_arc")
INPUT_SCHEMAS = {"treatment": "eav.treatment/1", "style_pack": "eav.style-pack-choice/1",
                 "cast": "eav.cast-proposal/1", "score_arc": "eav.score-arc/1"}
INPUT_STATUS = ("proposed", "confirmed")   # informational only: never read for a gate
REVIEW_KINDS = ("rubric", "promo")   # what a P5 wait holds the film or the drafts for (waiting.review); informational
CONFIRM_ORDER = INPUT_SLOTS
SOURCE_KINDS = ("maison_export", "text", "series")
ADAPTER_KEYS = ("id", "version", "input_path", "input_sha256", "evidence_path")
RIGHTS_BASES = ("public_domain", "owner_licence", "owned_original")
_HEX64 = re.compile(r"[0-9a-f]{64}")
WAIT_ON = ("owner", "root", "reviewer", "operator", "compute", "nobody")
MODES = ("real", "dry_run")
STAGE_STATUS = ("pending", "running", "done", "waiting", "error")
GATE_STATUS = ("open", "waiting", "passed")
AI_LABEL = "AI translation"
LANG_STATUS = ("pending_p4", "held_no_text", "unaligned", "active", "done")   # informational: never read for a gate
# The narration loop's actions (narrloop.ACTIONS); duplicated so state validation needs no loop import, and a test
# asserts the two stay equal. The narration block is informational and never read for a gate.
NARRATION_ACTIONS = ("split", "order", "await", "score", "words", "redo", "listen", "accept", "requote", "held")
NARRATION_KEYS = ("round", "order", "job", "score", "action")

TOP_KEYS = ("schema", "title_slug", "edition_id", "mode", "source", "langs", "stage", "stages", "gates",
            "waiting", "quote", "inputs", "narration", "review", "run_id", "updated_at")
REVIEW_KEYS = {"rubric": ("path", "sha256", "verdict"), "promo": ("path", "sha256", "status")}   # review.<lang>.<kind>
REVIEW_VALUES = {"verdict": ("ready_for_owner", "blocked"), "status": ("draft", "blocked")}
_REQUIRED = ("schema", "title_slug", "edition_id", "mode", "source", "langs", "stage", "stages", "gates", "inputs")


def path(root) -> Path:
    return Path(root) / "make" / "state.json"


def _atomic_write(p: Path, text: str) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=p.parent, prefix=f".{p.name}-", suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(text)
            f.flush()
            os.fsync(f.fileno())
        os.chmod(tmp, 0o644)
        os.replace(tmp, p)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)


def new(slug: str, edition_id: str, mode: str, source: dict, langs: list) -> dict:
    return {
        "schema": SCHEMA, "title_slug": slug, "edition_id": edition_id, "mode": mode,
        "source": dict(source), "langs": [dict(x) for x in langs],
        "stage": STAGES[0],
        "stages": {s: {"status": "pending", "attempts": 0, "run_id": None, "at": None} for s in STAGES},
        "gates": {g: {"status": "open", "evidence": None, "standing": False} for g in GATES},
        "waiting": None, "quote": None,
        "inputs": {k: None for k in INPUT_SLOTS},
        "run_id": None, "updated_at": None,
    }


def _bad_lang_root(v) -> bool:
    if not isinstance(v, str) or not v or "\\" in v or "\0" in v:
        return True
    pp = PurePosixPath(v)
    return pp.is_absolute() or ".." in pp.parts or len(pp.parts) < 2 or pp.parts[0] != "langs"


def _check_source(src) -> list:
    errs = []
    kind = src.get("kind")
    ad = src.get("adapter")
    if kind == "maison_export":
        if ad is not None:
            errs.append("source.adapter: a maison_export has no adapter (must be null)")
    elif kind in SOURCE_KINDS:
        if not isinstance(ad, dict):
            errs.append(f"source.adapter: a {kind} source needs an adapter block with {ADAPTER_KEYS}")
        else:
            if set(ad) != set(ADAPTER_KEYS):
                errs.append(f"source.adapter: keys must be exactly {ADAPTER_KEYS}")
            if ad.get("id") != kind:
                errs.append(f"source.adapter.id: must equal source.kind {kind!r}")
            h = ad.get("input_sha256")
            if not (isinstance(h, str) and _HEX64.fullmatch(h)):
                errs.append("source.adapter.input_sha256: must be a 64-hex string")
    rights = src.get("rights", {})
    if not isinstance(rights, dict) or not set(rights) <= {"basis", "public_domain_evidence"}:
        return errs + ["source.rights: must be {basis, public_domain_evidence}"]
    basis = rights.get("basis")
    pd = rights.get("public_domain_evidence", False)
    if basis is not None and basis not in RIGHTS_BASES:
        errs.append(f"source.rights.basis: must be null or one of RIGHTS_BASES {RIGHTS_BASES}")
    if not isinstance(pd, bool):
        errs.append("source.rights.public_domain_evidence: must be a boolean")
    elif pd and basis != "public_domain" and not (basis is None and kind == "maison_export"):
        errs.append("source.rights.public_domain_evidence: true needs basis public_domain")
    if kind == "series" and basis not in (None, "owned_original"):
        errs.append("source.rights.basis: a series source is owned_original (or null), never " + repr(basis))
    return errs


def _check_review(rev, langs) -> list:
    """The informational review block {lang: {kind: {path, sha256, verdict|status}}}: never read for a gate."""
    codes = [lg.get("lang") for lg in langs if isinstance(lg, dict)] if isinstance(langs, list) else []
    if not isinstance(rev, dict):
        return ["review: must be an object keyed by language"]
    errs = []
    for lang, kinds in rev.items():
        if lang not in codes:
            errs.append(f"review.{lang}: not one of the run's languages {codes}")
        elif not isinstance(kinds, dict):
            errs.append(f"review.{lang}: must be an object keyed by REVIEW_KINDS")
        else:
            for kind, blk in kinds.items():
                at = f"review.{lang}.{kind}"
                if kind not in REVIEW_KINDS:
                    errs.append(f"{at}: kind must be one of REVIEW_KINDS {REVIEW_KINDS}")
                elif not isinstance(blk, dict) or set(blk) != set(REVIEW_KEYS[kind]):
                    errs.append(f"{at}: must be an object with exactly {REVIEW_KEYS[kind]}")
                else:
                    if not (isinstance(blk["path"], str) and blk["path"]):
                        errs.append(f"{at}.path: must be a non-empty string")
                    if not (isinstance(blk["sha256"], str) and _HEX64.fullmatch(blk["sha256"])):
                        errs.append(f"{at}.sha256: must be a 64-hex string")
                    val = REVIEW_KEYS[kind][2]
                    if blk[val] not in REVIEW_VALUES[val]:
                        errs.append(f"{at}.{val}: must be one of {REVIEW_VALUES[val]}")
    return errs


def validate(doc) -> list:
    if not isinstance(doc, dict):
        return ["state: not an object"]
    errs = []
    for k in doc:
        if k not in TOP_KEYS:
            errs.append(f"{k}: unknown top-level key")
    for k in _REQUIRED:
        if k not in doc:
            errs.append(f"{k}: missing")
    if doc.get("schema") != SCHEMA:
        errs.append(f"schema: must be {SCHEMA}")
    for k in ("title_slug", "edition_id"):
        if k in doc and not (isinstance(doc[k], str) and doc[k]):
            errs.append(f"{k}: must be a non-empty string")
    if "mode" in doc and doc["mode"] not in MODES:
        errs.append(f"mode: must be one of {MODES}")
    src = doc.get("source")
    if "source" in doc:
        if not isinstance(src, dict):
            errs.append("source: must be an object")
        elif src.get("kind") not in SOURCE_KINDS:
            errs.append(f"source.kind: must be one of {SOURCE_KINDS}")
        else:
            errs.extend(_check_source(src))
    langs = doc.get("langs")
    if "langs" in doc:
        if not isinstance(langs, list) or not langs:
            errs.append("langs: must be a non-empty list")
        else:
            for i, lg in enumerate(langs):
                if not isinstance(lg, dict) or not isinstance(lg.get("lang"), str) or not lg.get("lang"):
                    errs.append(f"langs[{i}]: needs a lang code")
                elif lg.get("ai_translation") and lg.get("label") != AI_LABEL:
                    errs.append(f"langs[{i}].label: an ai_translation language must be labelled {AI_LABEL!r}")
                if isinstance(lg, dict) and lg.get("role") == "translation" and (
                        lg.get("ai_translation") is not True or lg.get("label") != AI_LABEL):
                    errs.append(f"langs[{i}]: a derived language needs ai_translation true and label {AI_LABEL!r}")
                if isinstance(lg, dict) and "status" in lg and lg["status"] not in LANG_STATUS:
                    errs.append(f"langs[{i}].status: must be one of LANG_STATUS {LANG_STATUS}")
                if isinstance(lg, dict) and lg.get("root") is not None and _bad_lang_root(lg["root"]):
                    errs.append(f"langs[{i}].root: must be a relative path under langs/")
    if "stage" in doc and doc["stage"] not in STAGES:
        errs.append(f"stage: must be one of {STAGES}")
    stages = doc.get("stages")
    if "stages" in doc:
        if not isinstance(stages, dict) or set(stages) != set(STAGES):
            errs.append("stages: keys must be exactly the make stages")
        else:
            for s, v in stages.items():
                if not isinstance(v, dict) or v.get("status") not in STAGE_STATUS:
                    errs.append(f"stages.{s}.status: must be one of {STAGE_STATUS}")
    gates = doc.get("gates")
    if "gates" in doc:
        if not isinstance(gates, dict) or set(gates) != set(GATES):
            errs.append("gates: keys must be exactly G1..G6")
        else:
            for g, v in gates.items():
                if not isinstance(v, dict) or v.get("status") not in GATE_STATUS:
                    errs.append(f"gates.{g}.status: must be one of {GATE_STATUS}")
                    continue
                if v["status"] == "passed" and not v.get("evidence"):
                    errs.append(f"gates.{g}.evidence: a passed gate needs evidence")
                if v.get("standing") is not False and not (v.get("standing") is True and g == "G4"):
                    errs.append(f"gates.{g}.standing: only G4 may be standing")
    w = doc.get("waiting")
    if w is not None:
        if not isinstance(w, dict) or w.get("on") not in WAIT_ON:
            errs.append(f"waiting.on: must be one of {WAIT_ON}")
        elif w.get("gate") is not None and w["gate"] not in GATES:
            errs.append("waiting.gate: must be G1..G6")
        if isinstance(w, dict) and w.get("input") is not None:
            if w["input"] not in INPUT_SLOTS:
                errs.append(f"waiting.input: must be absent, null or one of INPUT_SLOTS {INPUT_SLOTS}")
            else:
                if w.get("on") not in ("owner", "reviewer", "nobody"):
                    errs.append("waiting.input: needs waiting.on owner, reviewer or nobody")
                if w.get("gate") is not None:
                    errs.append("waiting.input: an input wait is never a gate (waiting.gate must be null)")
    if isinstance(w, dict) and w.get("review") is not None and w["review"] not in REVIEW_KINDS:
        errs.append(f"waiting.review: must be absent, null or one of REVIEW_KINDS {REVIEW_KINDS}")
    if isinstance(w, dict) and w.get("lang") is not None:
        codes = [lg.get("lang") for lg in langs if isinstance(lg, dict)] if isinstance(langs, list) else []
        if w["lang"] not in codes:
            errs.append(f"waiting.lang: must be one of the run's languages {codes}")
    errs += _check_review(doc.get("review"), langs) if "review" in doc and doc["review"] is not None else []
    nar = doc.get("narration")
    if "narration" in doc and nar is not None:
        codes = [lg.get("lang") for lg in langs if isinstance(lg, dict)] if isinstance(langs, list) else []
        if not isinstance(nar, dict):
            errs.append("narration: must be an object keyed by language")
        else:
            for lang, blk in nar.items():
                if lang not in codes:
                    errs.append(f"narration.{lang}: not one of the run's languages {codes}")
                elif not isinstance(blk, dict) or set(blk) - set(NARRATION_KEYS):
                    errs.append(f"narration.{lang}: must be an object with keys within {NARRATION_KEYS}")
                elif blk.get("action") is not None and blk["action"] not in NARRATION_ACTIONS:
                    errs.append(f"narration.{lang}.action: must be one of NARRATION_ACTIONS {NARRATION_ACTIONS}")
    ins = doc.get("inputs")
    if "inputs" in doc:
        if not isinstance(ins, dict) or set(ins) != set(INPUT_SLOTS):
            errs.append(f"inputs: keys must be exactly {INPUT_SLOTS}")
        else:
            for k, v in ins.items():
                if v is None:
                    continue
                if not isinstance(v, dict) or not all(isinstance(v.get(f), str) and v.get(f)
                                                      for f in ("schema", "path", "sha256", "version")):
                    errs.append(f"inputs.{k}: must be null or {{schema, path, sha256, version}}")
                    continue
                if v["schema"] != INPUT_SCHEMAS[k]:
                    errs.append(f"inputs.{k}.schema: must be {INPUT_SCHEMAS[k]}")
                if "status" in v and v["status"] not in INPUT_STATUS:
                    errs.append(f"inputs.{k}.status: must be one of INPUT_STATUS {INPUT_STATUS}")
    return errs


def set_narration(doc: dict, lang: str, **fields) -> dict:
    """Pure: the informational narration block for one language. Never read for a gate."""
    bad = [k for k in fields if k not in NARRATION_KEYS]
    if bad:
        raise ValueError(f"narration takes {NARRATION_KEYS}, not {bad}")
    if fields.get("action") is not None and fields["action"] not in NARRATION_ACTIONS:
        raise ValueError(f"action must be one of NARRATION_ACTIONS {NARRATION_ACTIONS}")
    if lang not in [lg.get("lang") for lg in doc.get("langs", []) if isinstance(lg, dict)]:
        raise ValueError(f"{lang!r} is not a language of this run")
    out = copy.deepcopy(doc)
    blk = dict(out.get("narration") or {})
    blk[lang] = {**(blk.get(lang) or {}), **fields}
    out["narration"] = blk
    return out


def load(root):
    p = path(root)
    if not p.exists():
        return None
    try:
        doc = json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        raise ValueError(f"{p}: unreadable ({e}); make rebuilds it") from e
    errs = validate(doc)
    if errs:
        raise ValueError(f"{p}: invalid ({'; '.join(errs)}); make rebuilds it")
    return doc


def write(root, doc) -> Path:
    errs = validate(doc)
    if errs:
        raise ValueError("invalid make state: " + "; ".join(errs))
    p = path(root)
    _atomic_write(p, json.dumps(doc, indent=2, ensure_ascii=False, sort_keys=True) + "\n")
    return p


def _resolve(root, file_path) -> Path:
    fp = Path(file_path)
    return fp if fp.is_absolute() else Path(root) / fp


def set_input(root, slot: str, file_path, schema: str, version: str, status: str = "proposed") -> dict:
    if slot not in INPUT_SLOTS:
        raise ValueError(f"{slot!r} is not an input slot {INPUT_SLOTS}; builders write nothing else")
    if schema != INPUT_SCHEMAS[slot]:
        raise ValueError(f"{slot} takes schema {INPUT_SCHEMAS[slot]}, not {schema!r}")
    if status not in INPUT_STATUS:
        raise ValueError(f"status must be one of INPUT_STATUS {INPUT_STATUS}")
    fp = _resolve(root, file_path)
    if not fp.is_file():
        raise ValueError(f"{fp}: not a file")
    doc = load(root)
    if doc is None:
        raise ValueError("no make state yet; run `eav make` first")
    try:
        rel = str(fp.resolve().relative_to(Path(root).resolve()))
    except ValueError:
        rel = str(fp)
    doc["inputs"][slot] = {"schema": schema, "path": rel, "sha256": sha256_file(fp), "version": version,
                        "status": status}
    write(root, doc)
    return doc


def carry_inputs(old, root) -> dict:
    out = {k: None for k in INPUT_SLOTS}
    if not isinstance(old, dict):
        return out
    for k in INPUT_SLOTS:
        v = old.get(k)
        if not isinstance(v, dict):
            continue
        fp = _resolve(root, v.get("path", ""))
        try:
            if fp.is_file() and sha256_file(fp) == v.get("sha256"):
                out[k] = dict(v)
        except OSError:
            pass
    return out
