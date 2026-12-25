"""Pre-use evidence checks. No network, file edits, release or legal sign-off.

Callers supply the complete input closure and accepted evidence from a trusted
controller. The input list must come from the real edit/build plan. For an
existing approval, pass its receipt_sha256 to detect any dependency change.
"""
import datetime as dt
import hashlib
import json
import os
import re
import stat
import unicodedata
from pathlib import Path


class ClearanceError(ValueError):
    """Do not use this asset. Replace or remove it, rebuild dependencies and rescan."""


MANIFEST = "rights-preflight.json"
POLICY = "rights-policy.json"
KINDS = frozenset("source script frame video music voice sound font brand caption metadata tool other".split())
PENDING = re.compile(
    r"(?:^|[\W_])(tbd|todo|tbc|unknown|unresolved|unlicensed|uncleared|dummy|pending|placeholder|"
    r"watermarked|draft|temp|temporary|tmp|scratch|proxy|preview|stub)(?:$|[\W_])", re.I)
MAX_DOCUMENT = 8 * 1024 * 1024


def _check(ok, why):
    if not ok:
        raise ClearanceError(why)


def _object(pairs):
    result = dict(pairs)
    _check(len(pairs) == len(result), "duplicate JSON field")
    return result


def _parse(raw):
    _check(0 < len(raw) <= MAX_DOCUMENT, "invalid document size")
    try:
        return json.loads(raw.decode("utf-8"), object_pairs_hook=_object,
                          parse_constant=lambda _: _check(False, "invalid number"))
    except ClearanceError:
        raise
    except (ValueError, RecursionError, OverflowError) as exc:
        raise ClearanceError("unreadable evidence or inventory") from exc


def _fields(obj, required, optional=""):
    needed = set(required.split())
    _check(type(obj) is dict and needed <= obj.keys() <= needed | set(optional.split()),
           "missing or unexpected fields")


def _hash(value):
    _check(type(value) is str and re.fullmatch("[0-9a-f]{64}", value), "invalid SHA-256")
    return value


def _text(s):
    _check(isinstance(s, str) and s and s == s.strip() and s.isprintable()
           and not PENDING.search(s) and s.casefold() not in ("n/a", "none", "null", "-", "?"),
           "unfinished name or provenance")
    return s


def _path(name):
    _text(name)
    parts = name.split("/")
    _check("\\" not in name and ":" not in name and len(name) <= 1024
           and all(p not in ("", ".", "..") and p == p.strip() for p in parts),
           "unsafe relative path")
    return name


def _read(root, name, expected=None, *, document=False):
    # Refuse aliases, devices, empty files and changes during a scan.
    path = root
    try:
        for part in _path(name).split("/"):
            path = path / part
            _check(not path.is_symlink(), "symlink in asset path")
        before = path.stat()
        _check(stat.S_ISREG(before.st_mode) and before.st_size > 0
               and path.resolve(strict=True).is_relative_to(root), "not a local nonempty file")
        if document:
            _check(before.st_size <= MAX_DOCUMENT, "oversize document")
        digest = hashlib.sha256()
        with path.open("rb") as f:
            first = f.read(1024 * 1024)
            digest.update(first)
            raw = first if document else b""
            for block in iter(lambda: f.read(1024 * 1024), b""):
                digest.update(block)
                if document:
                    _check(len(raw) + len(block) <= MAX_DOCUMENT, "oversize document")
                    raw += block
            after = os.fstat(f.fileno())
        def signature(s):
            return s.st_dev, s.st_ino, s.st_size, s.st_mtime_ns, s.st_ctime_ns
        _check(signature(before) == signature(after) == signature(path.stat()), "changed during scan")
        if not document and len(first) <= 256:
            marker = first.decode("utf-8", "ignore").strip()
            _check(not re.fullmatch(r"(?i)(?:placeholder|temp|pending|dummy|tbd|todo|draft)[.! ]*", marker),
                   "placeholder content")
    except (OSError, RuntimeError) as exc:
        raise ClearanceError("missing or unreadable local file") from exc
    result = digest.hexdigest()
    if expected is not None:
        _check(result == _hash(expected), "bytes differ from the recorded digest")
    return result, _parse(raw) if document else None


def _unique(values, *, empty=False):
    _check(type(values) is list and (empty or values) and all(type(v) is str for v in values)
           and len(set(values)) == len(values), "invalid or duplicate entries")
    return set(values)


def _scope(row):
    countries = _unique(row["territories"])
    channels = _unique(row["platforms"])
    _check(countries == {"WORLD"} or all(re.fullmatch("[A-Z]{2}", x) for x in countries),
           "incorrect territory scope")
    _check(all(re.fullmatch("[a-z][a-z0-9_-]{0,47}", _text(x)) for x in channels),
           "incorrect platform scope")
    term = row["through"]
    if term == "perpetual":
        return countries, channels, None
    try:
        end = dt.date.fromisoformat(term)
    except (TypeError, ValueError) as exc:
        raise ClearanceError("invalid term") from exc
    _check(end.isoformat() == term and end >= dt.datetime.now(dt.timezone.utc).date(), "expired term")
    return countries, channels, end


def _covers(grant, requested):
    regions, platforms, expiry = _scope(grant)
    needed, channels, through = requested
    _check((regions == {"WORLD"} or needed <= regions) and channels <= platforms
           and (expiry is None or (through is not None and through <= expiry)), "insufficient scope or term")


def _inventory(items):
    _check(type(items) is dict and items, "nonempty independent inventory required")
    seen = set()
    for name, digest in items.items():
        key = unicodedata.normalize("NFC", _path(name)).casefold()
        _check(key not in seen and key not in (MANIFEST, POLICY), "aliased input or control file")
        seen.add(key)
        _hash(digest)


def _references(rows):
    _check(type(rows) is list and rows, "missing evidence")
    seen = set()
    for row in rows:
        _fields(row, "path sha256")
        path = _path(row["path"])
        _check(path not in seen, "duplicate evidence")
        seen.add(path)
        yield path, _hash(row["sha256"])


def _evidence(root, obj, digest, reviewed, item, dependencies, requested, use):
    base = "schema files"
    _check(type(obj) is dict and type(obj.get("files")) is dict, "missing file binding")
    if item["basis"] == "original":
        _fields(obj, base + " creator method original", "dependencies")
        _check(obj["schema"] == "eav.origin.v1" and obj["original"] is True, "original proof required")
        _text(obj["creator"])
        _text(obj["method"])
        _check(digest in reviewed, "origin proof requires controller verification")
    else:
        _fields(obj, base + " basis territories platforms through commercial approved limits documents",
                "dependencies")
        _check(obj["schema"] == "eav.grant.v1" and digest in reviewed
               and obj["basis"] == item["basis"] and obj["approved"] is True
               and obj["commercial"] is True, "unverified commercial grant")
        _covers(obj, requested)
        for name, sha in _references(obj["documents"]):
            _check(name not in obj["files"], "an asset is not its own licensing document")
            _read(root, name, sha)
        _check(type(obj["limits"]) is list, "explicit limits list required")
        for limit in obj["limits"]:
            _fields(limit, "obligation proof", "use_sha256")
            _check(limit["obligation"] in ("attribution", "usage", "quota", "distribution"),
                   "unknown or outstanding restriction")
            if limit["obligation"] in ("quota", "usage") or "use_sha256" in limit:
                _check(use is not None and use == _hash(limit.get("use_sha256")),
                       "an independently reserved use is required")
            for name, sha in _references([limit["proof"]]):
                _read(root, name, sha)
    _inventory(obj["files"])
    path = item["path"]
    _check(obj["files"].get(path) == item["sha256"], "unbound evidence")
    links = obj.get("dependencies", {})
    _check(type(links) is dict and links.get(path, {}) == dependencies, "dependency evidence changed")


def require_clearance(root, inputs, *, reviewed=(), required=None, expected_receipt=None):
    """Check one complete production use. Do not reconstruct inputs from the rights manifest."""
    _check(required is not None, "independent distribution scope required")
    root = Path(root).resolve()
    digest, doc = _read(root, MANIFEST, document=True)
    _scan(root, inputs, doc, reviewed, required)
    receipt = hashlib.sha256(("eav.preflight.v1:" + digest).encode()).hexdigest()
    if expected_receipt is not None:
        _check(receipt == _hash(expected_receipt), "previous acceptance is stale")
    return {"status": "CLEAR", "receipt_sha256": receipt, "manifest_sha256": digest,
            "asset_count": len(inputs), "publication": False}


def _scan(root, inputs, doc, reviewed, required):
    _inventory(inputs)
    _check(type(reviewed) in (list, tuple, set, frozenset), "invalid trusted digest list")
    reviewed = {_hash(x) for x in reviewed}
    _fields(doc, "schema territories platforms through assets", "use_sha256")
    _check(doc["schema"] == "eav.rights.v1", "wrong manifest schema")
    requested = _scope(doc)
    use = _hash(doc["use_sha256"]) if "use_sha256" in doc else None
    _fields(required, "territories platforms through", "use_sha256")
    _check(_scope(required) == requested and required.get("use_sha256") == use,
           "distribution scope or reservation drift")
    rows = doc["assets"]
    _check(type(rows) is list and len(rows) == len(inputs), "incomplete or extra asset inventory")
    graph = {}
    for index, item in enumerate(rows, 1):
        try:
            _fields(item, "path sha256 kind basis depends_on evidence")
            name = _path(item["path"])
            _check(name not in graph and inputs.get(name) == _hash(item["sha256"]),
                   "duplicate, undeclared or changed asset")
            _check(type(item["kind"]) is str and item["kind"] in KINDS
                   and item["basis"] in ("original", "licensed", "public-domain"), "unresolved category")
            _read(root, name, item["sha256"])
            deps = _unique(item["depends_on"], empty=True)
            _check(deps <= inputs.keys() and name not in deps, "missing or self dependency")
            graph[name] = deps
            for ev_name, ev_hash in _references(item["evidence"]):
                _check(ev_name not in inputs, "asset cannot attest itself")
                _, obj = _read(root, ev_name, ev_hash, document=True)
                _evidence(root, obj, ev_hash, reviewed, item, {k: inputs[k] for k in deps}, requested, use)
        except ClearanceError as exc:
            raise ClearanceError(f"asset {index}: {exc}") from exc
    _acyclic(graph)


def _acyclic(graph):
    # Process in dependency order. A cycle has no root.
    while graph:
        ready = [n for n, deps in graph.items() if deps.isdisjoint(graph)]
        _check(ready, "cyclic asset dependency")
        for n in ready:
            del graph[n]


def propose_recovery(root, inputs, failed, *, plan_sha256, required, reviewed=()):
    """Use one trusted interchangeable group. Never adopt, mutate or approve the new cut."""
    root = Path(root).resolve()
    _inventory(inputs)
    _path(failed)
    _fields(required, "territories platforms through", "use_sha256")
    _scope(required)
    _, plan = _read(root, "rights-replacements.json", _hash(plan_sha256), document=True)
    _fields(plan, "schema path sha256 kind optional equivalents")
    _check(plan["schema"] == "eav.replacements.v1" and plan["path"] == failed
           and inputs.get(failed) == _hash(plan["sha256"]) and type(plan["optional"]) is bool
           and type(plan["equivalents"]) is list, "unbound replacement rules")
    _, doc = _read(root, MANIFEST, document=True)
    _fields(doc, "schema territories platforms through assets", "use_sha256")
    _check(type(doc["assets"]) is list, "missing asset inventory")
    index = {}
    for row in doc["assets"]:
        _fields(row, "path sha256 kind basis depends_on evidence")
        name = _path(row["path"])
        _check(name not in index and _unique(row["depends_on"], empty=True) <= inputs.keys(),
               "corrupt dependency list")
        index[name] = row
    _check(index.keys() == inputs.keys() and index[failed]["kind"] == plan["kind"]
           and index[failed]["sha256"] == plan["sha256"],
           "unmatched replacement group")
    # A corrupt graph is not a failed asset. It cannot safely determine what to invalidate.
    _acyclic({name: set(row["depends_on"]) for name, row in index.items()})

    def check(rows):
        _scan(root, {r["path"]: inputs.get(r["path"], r["sha256"]) for r in rows},
              dict(doc, assets=rows), reviewed, required)

    # Verify that the named item, rather than a different asset, is unresolved.
    closure = {failed}
    for _ in range(len(index)):
        parents = {p for name in closure for p in index[name]["depends_on"]}
        if parents <= closure:
            break
        closure |= parents
    try:
        check([index[name] for name in closure])
    except ClearanceError:
        pass
    else:
        raise ClearanceError("item already cleared")
    stale = {failed}
    while True:
        affected = {k for k, r in index.items() if stale.intersection(r["depends_on"])}
        if affected <= stale:
            break
        stale |= affected
    kept = [r for k, r in index.items() if k not in stale]
    result = {"status": "HOLD", "action": "hold", "stale": sorted(stale),
              "invalidate": ["assembly", "reviews", "delivery"], "publication": False}
    if kept:
        try:
            check(kept)
        except ClearanceError:
            return result
    for candidate in plan["equivalents"]:
        try:
            _fields(candidate, "path sha256 kind basis depends_on evidence")
            _check(candidate["kind"] == plan["kind"] and _path(candidate["path"]) not in index
                   and candidate["sha256"] != plan["sha256"], "not an independent equivalent")
            check([*kept, candidate])
        except ClearanceError:
            continue
        return dict(result, status="REBUILD_REQUIRED", action="replace", replacement=candidate)
    if plan["optional"] and kept:
        return dict(result, status="REBUILD_REQUIRED", action="remove")
    return result


def production(record):
    """Every new job is managed by default. Only explicit noncommercial fixtures opt out."""
    return ("rights_preflight" in record or record.get("commercial") is True
            or record.get("private_test") is False
            or (record.get("commercial") is not False and record.get("private_test") is not True))


def _stage(stage):
    # The legitimate operation "preview" is distinct from a provisional asset filename.
    _check(type(stage) is str and re.fullmatch("[a-z][a-z0-9_-]{0,63}", stage),
           "invalid operation name")
    return stage


def _pin(key, stage):
    """Nested stages can have independent launcher pins, e.g. EAV_RIGHTS_RESERVATION_SHA256_ASSEMBLE."""
    suffix = _stage(stage).upper().replace("-", "_")
    return os.environ.get(key + "_" + suffix, os.environ.get(key))


def policy_configured():
    return any(k == "EAV_RIGHTS_POLICY_SHA256" or k.startswith("EAV_RIGHTS_POLICY_SHA256_")
               for k in os.environ)


def reservation_binding(root, stage, policy_sha256, use_sha256):
    """Bind a verified ledger allocation to this worker, policy and operation."""
    fields = ["eav.use.v1", str(Path(root).resolve()), _stage(stage),
              _hash(policy_sha256), _hash(use_sha256)]
    return hashlib.sha256(json.dumps(fields, separators=(",", ":")).encode()).hexdigest()


def guard(root, stage, *, known=(), record=None):
    """Controller pin is authoritative. Never grant clearance to an unconfigured legacy job."""
    root = Path(root).resolve()
    pin = _pin("EAV_RIGHTS_POLICY_SHA256", stage)
    marked = isinstance(record, dict) and (record.get("commercial") is True
                                           or record.get("private_test") is False
                                           or "rights_preflight" in record)
    if not policy_configured() and not marked and not any(os.path.lexists(root / p)
                                               for p in (POLICY, MANIFEST, "rights-required.json", "rights-replacements.json")):
        return None
    _check(pin, "managed commercial work requires the controller's policy pin")
    _, policy = _read(root, POLICY, pin, document=True)
    _fields(policy, "schema required stages inputs reviewed receipt_sha256")
    _check(policy["schema"] == "eav.policy.v1" and stage in _unique(policy["stages"]),
           "stage outside pinned policy")
    _fields(policy["required"], "territories platforms through", "use_sha256")
    # Limited rights cannot travel to another workspace as part of the asset ZIP.
    # The launcher checks the ledger and supplies a distinct, per-use binding.
    if "use_sha256" in policy["required"]:
        ticket = reservation_binding(root, stage, pin, policy["required"]["use_sha256"])
        _check(ticket == _pin("EAV_RIGHTS_RESERVATION_SHA256", stage),
               "missing or stale ledger reservation binding")
    items = policy["inputs"]
    _inventory(items)
    for filename in known:
        try:
            name = (root / filename).absolute().relative_to(root).as_posix()
        except (TypeError, ValueError) as exc:
            raise ClearanceError("input outside the managed workspace") from exc
        path = root / _path(name)
        if path.is_dir():
            _check(not any(p.is_symlink() for p in (path, *path.parents) if p.is_relative_to(root)),
                   "symlink in input directory")
            def walk(directory):
                for child in directory.iterdir():
                    _check(not child.is_symlink(), "symlink in input directory")
                    if child.is_dir():
                        yield from walk(child)
                    else:
                        yield child.relative_to(root).as_posix()
            names = set(walk(path))
        else:
            names = {name}
        _check(names and names <= items.keys(), "an actual input is absent from the controller inventory")
    checked = require_clearance(root, items, reviewed=policy["reviewed"], required=policy["required"],
                                expected_receipt=_hash(policy["receipt_sha256"]))
    return dict(checked, inventory_sha256=sorted(set(items.values())))


def main():
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("--inputs", type=Path, required=True)
    parser.add_argument("--reviewed", type=Path, help="trusted list of accepted origin and grant digests")
    parser.add_argument("--required", type=Path, help="independent distribution scope, required for clearance")
    parser.add_argument("--expected-receipt")
    parser.add_argument("--recover", metavar="ASSET", help="resolve an unusable asset against pinned alternatives")
    parser.add_argument("--plan-sha256", help="independent replacement plan digest")
    args = parser.parse_args()
    try:
        if args.recover or args.plan_sha256:
            if not (args.recover and args.plan_sha256 and args.required and not args.expected_receipt):
                raise ClearanceError("recovery requires an asset, trusted plan and scope, without a prior receipt")
            result = propose_recovery(args.root, _parse(args.inputs.read_bytes()), args.recover,
                                      plan_sha256=args.plan_sha256, required=_parse(args.required.read_bytes()),
                                      reviewed=_parse(args.reviewed.read_bytes()) if args.reviewed else ())
            print(json.dumps(result, sort_keys=True))
            # A recommendation cannot authorize reuse, render or upload.
            return 3 if result["status"] == "REBUILD_REQUIRED" else 2
        result = require_clearance(args.root, _parse(args.inputs.read_bytes()),
                                   reviewed=_parse(args.reviewed.read_bytes()) if args.reviewed else (),
                                   required=_parse(args.required.read_bytes()) if args.required else None,
                                   expected_receipt=args.expected_receipt)
    except (OSError, ValueError) as exc:
        print(json.dumps({"status": "HOLD", "publication": False,
                          "reason": str(exc) if isinstance(exc, ClearanceError) else "unreadable control file",
                          "next": "Use a cleared replacement or remove it, rebuild affected work and rescan."}))
        return 2
    print(json.dumps(result, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
