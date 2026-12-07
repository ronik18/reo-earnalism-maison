"""The series release pack (schema eav.release-pack/1): one film's claims, faceless stills, sensitivity items and legal
clearance read together into a hold.

The status is exactly `held` or `ready_for_owner_review` and nothing else: the pack never says, and never records, that
anything is approved, published or scheduled. Every gate fails closed: a missing or unreadable file, a still with no
usable face verdict, a malformed clearance or sensitivity file and an open sensitivity item each hold the pack. The
face gate's verdicts are a screening, not a certificate: while its thresholds are not calibrated (the gate's own
`thresholds_calibrated` flag) the pack says so. Read-only apart from `<film_dir>/release-pack.json`: no spending, no
provider call, no network, and the owner's files (clearance, sensitivity, claims) are never edited."""
import json
from pathlib import Path

from . import claims, sourcerights

SCHEMA = "eav.release-pack/1"
SENSITIVITY_SCHEMA = "eav.series-sensitivity/1"
STATUS_HELD = "held"
STATUS_READY = "ready_for_owner_review"
SENSITIVITY = Path(__file__).resolve().parents[2] / "references" / "series-sensitivity.json"


def _read(path) -> object:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _is_int(v) -> bool:
    return isinstance(v, int) and not isinstance(v, bool)


# ------------------------------------------------------------------------------------------------ claims
def _claims_problems(root: Path, film_dir: Path, film_no: int, scenes: list) -> tuple:
    """(problems, plans): what `eav.cli claims` would print for this film, a missing ledger included."""
    ledger = film_dir / "claims.json"
    plans, problems = claims.load_plans(film_dir, scenes)
    try:
        doc = _read(ledger)
    except (OSError, ValueError) as e:
        return problems + [f"claims: no usable ledger at {ledger} ({type(e).__name__}: {e})"], plans
    if not isinstance(doc, dict):
        return problems + [f"claims: {ledger} is not a JSON object"], plans
    src = doc.get("source") if isinstance(doc.get("source"), dict) else {}
    chapter = Path(str(src.get("path") or ""))
    chapter = chapter if chapter.is_absolute() else root / chapter
    if not src.get("path") or not chapter.is_file():
        return problems + [f"claims: the ledger's source {src.get('path')!r} is not a readable chapter text"], plans
    if doc.get("film") != film_no:
        problems.append(f"claims: the ledger is for film {doc.get('film')!r}, not {film_no}")
    try:
        text = chapter.read_bytes().decode("utf-8")   # bytes: a CRLF file hashes as it is on disk
    except (OSError, ValueError) as e:
        return problems + [f"claims: the chapter text {chapter} is unreadable ({type(e).__name__}: {e})"], plans
    return problems + claims.check(doc, text, plans), plans


# ------------------------------------------------------------------------------------------------ faceless stills
def _verdict_problem(doc) -> str | None:
    """Why one `.face.json` is not a clean faceless pass (None: it is). An unreadable still, a verdict made without
    `expect_no_face`, a face found, a review finding and a verdict that judged no frame all fail."""
    if not isinstance(doc, dict):
        return "its verdict is not a JSON object"
    if doc.get("unreadable"):
        return "the image could not be read, so it was not judged (an unreadable image is not faceless)"
    if doc.get("expect_no_face") is not True:
        return "it was not judged as a faceless shot (expect_no_face is not true)"
    if doc.get("pass") is not True:
        return "the face gate did not pass it"
    if doc.get("needs_review"):
        return "the face gate left it needing review"
    if not _is_int(doc.get("faces_found")) or doc["faces_found"] != 0:
        return f"faces_found is {doc.get('faces_found')!r}, not 0"
    if not _is_int(doc.get("sampled")) or doc["sampled"] < 1:
        return "no frame was judged"
    return None


def _faceless(root: Path, plans: list) -> tuple:
    """(problems, calibrated flags): every shot of the film needs at least one face verdict `qc/faces/<scene>/<key>.face.json`
    with key `<scene>-<n>` (the still) or `<scene>-<n>-...` (a Wan clip's chain), and every such verdict must be clean."""
    problems, flags = [], []
    if not plans:
        problems.append("faceless: the film has no shot plan, so no still was checked")
    for sp in plans:
        sid = sp.get("scene_id")
        d = root / "qc" / "faces" / str(sid)
        shots = sp.get("shots") or []
        if not shots:
            problems.append(f"faceless: scene {sid} has no shots")
        for s in shots:
            key = f"{sid}-{s.get('n')}"
            files = sorted(p for p in d.glob("*.face.json") if p.name[:-len(".face.json")] == key
                           or p.name.startswith(key + "-")) if d.is_dir() else []
            if not files:
                problems.append(f"faceless: shot {key} has no face verdict in {d} (an unjudged still is not faceless)")
            for p in files:
                try:
                    doc = _read(p)
                except (OSError, ValueError) as e:
                    problems.append(f"faceless: {p.name} is unreadable ({type(e).__name__}); an unjudged still is not faceless")
                    continue
                why = _verdict_problem(doc)
                if why:
                    problems.append(f"faceless: shot {key} ({p.name}): {why}")
                    continue
                flags.append(doc.get("thresholds_calibrated") is True)
    return problems, flags


# ------------------------------------------------------------------------------------------------ sensitivity
def _sensitivity(film_dir: Path, sensitivity_path) -> tuple:
    """({item id: "open" | "cleared"}, problems). Cleared only by the owner's file {"cleared": [ids], "by", "quote"};
    a missing or malformed file clears nothing."""
    try:
        ref = _read(SENSITIVITY)
        items = ref["items"]
        if ref.get("schema") != SENSITIVITY_SCHEMA or not items:
            raise ValueError("wrong schema or no items")
        ids = [i["id"] for i in items]
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as e:
        return {}, [f"sensitivity: the item list {SENSITIVITY} is unusable ({type(e).__name__}: {e})"]
    path = Path(sensitivity_path) if sensitivity_path else film_dir / "sensitivity.json"
    out, problems = {i: "open" for i in ids}, []
    try:
        doc = _read(path)
    except (OSError, ValueError) as e:
        problems.append(f"sensitivity: the owner's file {path} is missing or unreadable ({type(e).__name__}); nothing is cleared")
        doc = None
    else:
        ok = (isinstance(doc, dict) and isinstance(doc.get("cleared"), list)
              and all(isinstance(c, str) for c in doc["cleared"])
              and all(isinstance(doc.get(k), str) and doc[k].strip() for k in ("by", "quote")))
        if not ok:
            problems.append(f"sensitivity: {path} is not {{\"cleared\": [ids], \"by\", \"quote\"}}; nothing is cleared")
            doc = None
    if doc:
        for c in doc["cleared"]:
            if c in out:
                out[c] = "cleared"
    problems += [f"sensitivity: item {i} is open (the owner has not cleared it)" for i, v in out.items() if v == "open"]
    return out, problems


# ------------------------------------------------------------------------------------------------ clearance
def _clearance(root: Path, clearance_path) -> list:
    """Why the legal clearance does not hold (empty: it does). The owner's clearance block is re-verified against its
    evidence, the policy and the exact input as they are now, and must cover every active region."""
    path = Path(clearance_path) if clearance_path else root / "clearance.json"
    try:
        doc = _read(path)
    except (OSError, ValueError) as e:
        return [f"clearance: no usable clearance file at {path} ({type(e).__name__}); held until the owner's legal clearance is recorded"]
    block = doc.get("clearance") if isinstance(doc, dict) and isinstance(doc.get("clearance"), dict) else doc
    if not isinstance(block, dict):
        return [f"clearance: {path} is not a clearance object"]
    try:
        reasons = list(sourcerights.verify_clearance(block, policy_path=sourcerights.POLICY))
        want = sourcerights.active_regions(sourcerights.POLICY)[0]
    except (ValueError, OSError, KeyError, TypeError) as e:
        return [f"clearance: could not be verified ({type(e).__name__}: {e})"]
    regions = block.get("regions")
    if not isinstance(regions, list) or not set(want) <= set(regions):
        missing = sorted(set(want) - set(regions if isinstance(regions, list) else []))
        reasons.append(f"region coverage: the clearance does not cover every active region (missing {missing})")
    return [r if r.startswith("clearance") else f"clearance: {r}" for r in reasons]


# ------------------------------------------------------------------------------------------------ the pack
def _scenes(root: Path, film_no: int) -> list:
    try:
        plan = _read(root / "plan.json")
        return [sc["scene_id"] for sc in plan["plan"]["films"][film_no - 1]["scenes"]]
    except (OSError, ValueError, IndexError, KeyError, TypeError) as e:
        raise ValueError(f"film {film_no} is not in {root / 'plan.json'} ({type(e).__name__})") from e


def build(root, film_no: int, *, clearance_path: str | None = None, sensitivity_path: str | None = None) -> dict:
    """Read the film's gates and write `<film_dir>/release-pack.json`. ValueError when the film is not in plan.json."""
    root = Path(root)
    if not _is_int(film_no) or film_no < 1:
        raise ValueError("film must be a whole number from 1")
    scenes = _scenes(root, film_no)
    film_dir = root / "film" / f"film-{film_no:02d}"
    claim_problems, plans = _claims_problems(root, film_dir, film_no, scenes)
    face_problems, flags = _faceless(root, plans)
    sens, sens_problems = _sensitivity(film_dir, sensitivity_path)
    clear_problems = _clearance(root, clearance_path)
    calibrated = bool(flags) and all(flags)
    notes = []
    if not calibrated:
        notes.append("The face gate's thresholds are not calibrated (or no verdict carried that flag): a faceless pass is a "
                     "screening result, not certification. The owner's look at the stills stands in for it.")
    reasons = claim_problems + face_problems + sens_problems + clear_problems
    pack = {"schema": SCHEMA, "film": film_no,
            "status": STATUS_HELD if reasons else STATUS_READY,
            "reasons": reasons,
            "claims_ok": not claim_problems,
            "faceless_ok": not face_problems,
            "sensitivity": sens,
            "clearance_ok": not clear_problems,
            "face_gate": {"thresholds_calibrated": calibrated},
            "notes": notes}
    film_dir.mkdir(parents=True, exist_ok=True)
    (film_dir / "release-pack.json").write_text(json.dumps(pack, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return pack
