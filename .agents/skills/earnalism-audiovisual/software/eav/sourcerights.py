"""The owner's rights evidence for a source (`eav.source-rights/1`), verified against the policy whitelist.

Read-only. The owner writes the evidence file (see `references/sources.md`); this module only checks it. It never
writes a file, never opens a `ref` URL, never infers or defaults a basis and never types a region list: the active
regions come from `contracts/publication-policy.json` `whitelist` and a missing or malformed policy fails closed."""
import json
from pathlib import Path

from . import makestate
from .record import sha256_file

SCHEMA = "eav.source-rights/1"
CLEARANCE_SCHEMA = "eav.source-clearance/1"
BASES = makestate.RIGHTS_BASES
REGION_STATUS = {"public_domain": "public_domain", "owner_licence": "licensed", "owned_original": "owned"}
DRAFT_MARKERS = ("DRAFT_PENDING_OWNER_APPROVAL", "DRAFT")
REPO = Path(__file__).resolve().parents[4]   # same checkout as make.REPO (not imported: make will import this module)
POLICY = REPO / "contracts" / "publication-policy.json"
COMMISSIONED_BASIS = "commissioned_ai_assisted"   # NOT in BASES: it clears no region and no film pipeline accepts it
TEMPLATE_FIELDS = ("schema", "basis", "by", "quote", "at", "input_sha256", "regions", "evidence", "licence",
                   "owner_approval")


def active_regions(policy_path=POLICY) -> tuple[list[str], str]:
    """(whitelist, policy sha256). ValueError when the policy is missing or its whitelist is not usable."""
    p = Path(policy_path)
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        raise ValueError(f"publication policy unreadable ({p}): {e}") from e
    wl = data.get("whitelist") if isinstance(data, dict) else None
    if (not isinstance(wl, list) or not wl
            or not all(isinstance(c, str) and len(c) == 2 and c.isalpha() and c.isupper() for c in wl)):
        raise ValueError(f"publication policy {p}: whitelist must be a non-empty list of 2-letter codes")
    return list(wl), sha256_file(p)


def _resolve(base: Path, rel) -> Path:
    p = Path(str(rel))
    return p if p.is_absolute() else base.parent / p


def _file_sha_problem(base: Path, entry, what: str) -> str | None:
    if not isinstance(entry, dict) or not entry.get("path") or not entry.get("sha256"):
        return f"{what}: needs a path and a sha256"
    f = _resolve(base, entry["path"])
    try:
        got = sha256_file(f)
    except OSError:
        return f"{what}: file {entry['path']} is unreadable"
    if got != entry["sha256"]:
        return f"{what}: {entry['path']} sha256 {got} != declared {entry['sha256']}"
    return None


def stored_path(p) -> str:
    """How a source export and its clearance record a file (an input text, the owner's evidence): relative to the git
    checkout that holds it, POSIX, so the record reads the same in every checkout of the repository (CI's runner,
    another session's, the owner's Mac); absolute only for a file outside any checkout. An absolute path recorded
    before 15 Dec 2026 still reads (resolve_stored)."""
    p = Path(p).resolve()
    for d in p.parents:
        if (d / ".git").exists():
            return p.relative_to(d).as_posix()
    return str(p)


def _checkout(start):
    """The git checkout holding `start` (the nearest ancestor with a .git entry), or None."""
    b = Path(start).resolve()
    for d in (b, *b.parents):
        if (d / ".git").exists():
            return d
    return None


def resolve_stored(p, base=None) -> Path:
    """A path as stored_path recorded it: an absolute one as it is (or, missing, its tail in this checkout); a relative
    one in the first of these checkouts that has it: the one holding `base` (the export, the title root), the one holding this skill (where the titles
    and fixtures live), the working directory. A file found in the wrong checkout still fails its sha256 binding."""
    q = Path(p)
    roots = [r for r in (_checkout(base) if base is not None else None, _checkout(__file__), Path.cwd()) if r]
    if q.is_absolute():
        if q.exists() or not roots:
            return q
        # An absolute path recorded in another checkout (before 15 Dec 2026, e.g. /home/user/<repo>/production/...):
        # the same file in this checkout, found by its longest path tail that exists here. The caller's sha256
        # binding still decides whether it is the recorded file.
        for i in range(1, len(q.parts)):
            tail = Path(*q.parts[i:])
            for r in roots:
                if (r / tail).is_file():
                    return r / tail
        return q
    for r in roots:
        if (r / q).exists():
            return r / q
    return roots[0] / q


def check(evidence_path, input_sha256: str, *, policy_path=POLICY, basis_required: str | None = None) -> dict:
    """Verify the owner's evidence file. `clearance` is present only when ok."""
    reasons: list[str] = []
    ep = Path(evidence_path)
    regions, policy_sha = active_regions(policy_path)
    if ep.is_symlink():
        try:
            target = ep.resolve(strict=True)
        except (OSError, RuntimeError) as e:
            return {"ok": False, "reasons": [f"evidence {ep} is a symlink that does not resolve: {e}"], "clearance": None}
        if target.parent != ep.parent.resolve():
            return {"ok": False, "clearance": None,
                    "reasons": [f"evidence {ep} is a symlink to {target}, outside the evidence folder "
                                f"{ep.parent.resolve()}; copy the evidence file into the folder"]}
    ep = ep.resolve()   # the verified path is the resolved one: a later symlink swap cannot change what was hashed
    try:
        raw = ep.read_text(encoding="utf-8")
        d = json.loads(raw)
    except (OSError, ValueError) as e:
        return {"ok": False, "reasons": [f"evidence {ep} unreadable: {e}"], "clearance": None}
    if not isinstance(d, dict):
        return {"ok": False, "reasons": [f"evidence {ep} is not an object"], "clearance": None}
    if d.get("schema") != SCHEMA:
        reasons.append(f"schema must be {SCHEMA}, got {d.get('schema')!r}")
    for m in DRAFT_MARKERS:
        if m in raw:
            reasons.append(f"draft marker {m} in the evidence file; the owner has not approved it")
            break
    basis = d.get("basis")
    if basis not in BASES:
        reasons.append(f"basis must be one of {BASES}, got {basis!r} (never defaulted)")
        basis = None
    elif basis_required is not None and basis != basis_required:
        reasons.append(f"basis {basis} but {basis_required} is required here")
    for k in ("by", "quote", "at"):
        if not isinstance(d.get(k), str) or not d[k].strip():
            reasons.append(f"{k} is empty")
    if "owner_approval" in d and (not isinstance(d["owner_approval"], str) or not d["owner_approval"].strip()):
        reasons.append("owner_approval is empty")
    if d.get("input_sha256") != input_sha256:
        reasons.append(f"input_sha256 {d.get('input_sha256')} != this input {input_sha256}")
    regs = d.get("regions") if isinstance(d.get("regions"), dict) else {}
    want = REGION_STATUS.get(basis)
    for code in regions:
        row = regs.get(code)
        if not isinstance(row, dict) or "status" not in row:
            reasons.append(f"region {code} missing from the evidence")
        elif want is not None and row["status"] != want:
            reasons.append(f"region {code} status {row['status']!r} does not match basis {basis} ({want!r})")
    ev = d.get("evidence")
    if not isinstance(ev, list) or not ev:
        reasons.append("evidence list is empty")
    else:
        for i, e in enumerate(ev):
            p = _file_sha_problem(ep, e, f"evidence[{i}]")
            if p:
                reasons.append(p)
    if basis == "owner_licence":
        p = _file_sha_problem(ep, d.get("licence"), "licence")
        if p:
            reasons.append(p)
    if reasons:
        return {"ok": False, "reasons": reasons, "clearance": None}
    clearance = {"schema": CLEARANCE_SCHEMA, "basis": basis, "evidence_path": stored_path(ep),
                 "evidence_sha256": sha256_file(ep), "input_sha256": input_sha256, "policy_sha256": policy_sha,
                 "regions": list(regions), "ignored_regions": sorted(c for c in regs if c not in regions),
                 "by": d["by"], "at": d["at"]}
    return {"ok": True, "reasons": [], "clearance": clearance}


def verify_clearance(clearance: dict, *, policy_path=POLICY, base=None) -> list[str]:
    """Re-check a clearance block against the files as they are now. [] means still cleared. `base` is a path inside
    the checkout the block belongs to (its export or title root): a repo-relative evidence_path resolves there."""
    if not isinstance(clearance, dict) or clearance.get("schema") != CLEARANCE_SCHEMA:
        return [f"clearance schema must be {CLEARANCE_SCHEMA}"]
    reasons: list[str] = []
    ep = clearance.get("evidence_path")
    if not ep or not clearance.get("input_sha256"):
        return ["clearance lacks evidence_path or input_sha256"]
    ep = resolve_stored(ep, base)
    try:
        _, policy_sha = active_regions(policy_path)
    except ValueError as e:
        return [str(e)]
    res = check(ep, clearance["input_sha256"], policy_path=policy_path, basis_required=clearance.get("basis"))
    reasons.extend(res["reasons"])
    try:
        now = sha256_file(ep)
    except OSError:
        now = None
    if now != clearance.get("evidence_sha256"):
        reasons.append(f"evidence_sha256 {clearance.get('evidence_sha256')} != the file now ({now}); the owner must re-clear")
    if policy_sha != clearance.get("policy_sha256"):
        wl, _ = active_regions(policy_path)
        was = clearance.get("regions") or []
        reasons.append(f"policy_sha256 {clearance.get('policy_sha256')} != the policy now ({policy_sha}); "
                       f"regions then {was}, now {wl}; added {sorted(set(wl) - set(was))}")
    return reasons


def check_commissioned(evidence_path, input_sha256: str) -> dict:
    """Verify the owner's evidence for an original script Earnalism commissioned and directed through its AI-assisted
    workflow (basis `commissioned_ai_assisted`). `commissioned` is present only when ok.

    It records the owner's authorisation to proceed and nothing more: `ownership_claim` is `none_asserted`, `exclusive`
    is false, no region is cleared or owned (`regions_cleared` is always []), and the basis is not in BASES, so `check`,
    `init` and `make` never accept it as a clearance. Region eligibility stays the release gate's own decision
    (references/release-compliance.md). It is read by the scene-less music and sound job of a title that has no
    third-party source text (`eav init-original`)."""
    ep = Path(evidence_path)
    if ep.is_symlink() or not ep.is_file():
        return {"ok": False, "commissioned": None, "reasons": [f"evidence {ep} is not a plain file"]}
    ep = ep.resolve()
    try:
        raw = ep.read_text(encoding="utf-8")
        d = json.loads(raw)
    except (OSError, ValueError) as e:
        return {"ok": False, "commissioned": None, "reasons": [f"evidence {ep} unreadable: {e}"]}
    if not isinstance(d, dict):
        return {"ok": False, "commissioned": None, "reasons": [f"evidence {ep} is not an object"]}
    reasons = []
    if d.get("schema") != SCHEMA:
        reasons.append(f"schema must be {SCHEMA}, got {d.get('schema')!r}")
    for m in DRAFT_MARKERS:
        if m in raw:
            reasons.append(f"draft marker {m} in the evidence file; the owner has not approved it")
            break
    if d.get("basis") != COMMISSIONED_BASIS:
        reasons.append(f"basis must be {COMMISSIONED_BASIS}, got {d.get('basis')!r}")
    for k in ("by", "quote", "at"):
        if not isinstance(d.get(k), str) or not d[k].strip():
            reasons.append(f"{k} is empty (the owner's authorising words, who and when)")
    if d.get("input_sha256") != input_sha256:
        reasons.append(f"input_sha256 {d.get('input_sha256')} != this script {input_sha256}")
    if d.get("ownership_claim") != "none_asserted":
        reasons.append("ownership_claim must be none_asserted: this basis authorises use, it asserts no ownership")
    if d.get("exclusive") is not False:
        reasons.append("exclusive must be false")
    if d.get("third_party_source_text") is not False:
        reasons.append("third_party_source_text must be false: a title built on another's text needs its own clearance")
    if d.get("regions"):
        reasons.append("a commissioned basis clears no region; region eligibility is the release gate's decision")
    p = _file_sha_problem(ep, d.get("record"), "record (the owner's words as kept)")
    if p:
        reasons.append(p)
    if reasons:
        return {"ok": False, "commissioned": None, "reasons": reasons}
    return {"ok": True, "reasons": [], "commissioned": {
        "basis": COMMISSIONED_BASIS, "ownership_claim": "none_asserted", "exclusive": False, "regions_cleared": [],
        "evidence_path": stored_path(ep), "evidence_sha256": sha256_file(ep), "input_sha256": input_sha256,
        "by": d["by"], "at": d["at"], "quote": d["quote"], "record": dict(d["record"])}}


def verify_commissioned(block, *, base=None) -> list[str]:
    """Re-check a commissioned block against the files as they are now. [] means it still holds."""
    if not isinstance(block, dict) or block.get("basis") != COMMISSIONED_BASIS:
        return [f"basis must be {COMMISSIONED_BASIS}"]
    if not block.get("evidence_path") or not block.get("input_sha256"):
        return ["the commissioned block lacks evidence_path or input_sha256"]
    ep = resolve_stored(block["evidence_path"], base)
    res = check_commissioned(ep, block["input_sha256"])
    reasons = list(res["reasons"])
    try:
        now = sha256_file(ep)
    except OSError:
        now = None
    if now != block.get("evidence_sha256"):
        reasons.append(f"evidence_sha256 {block.get('evidence_sha256')} != the file now ({now}); the owner must re-authorise")
    if block.get("ownership_claim") != "none_asserted" or block.get("exclusive") is not False \
            or block.get("regions_cleared") != []:
        reasons.append("the block asserts ownership, exclusivity or a cleared region, which this basis never does")
    return reasons
