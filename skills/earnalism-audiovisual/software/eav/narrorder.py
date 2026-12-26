"""The narration order: make's work item for root's ElevenLabs step. A document (`eav.narration-order/1`) that names the
takes of one language's takes plan, the round of each, the reason of each redo and the most credits the tagged scripts
may use. It is not an approval: it carries no `by`, `quote`, `approved` or `decision` key at any depth, and no reason of
it begins `owner:`. `make` writes it (`write`); `eleven reserve --order` only reads it (`load`), checks it against the
sha256 that was recorded when it was written, and refuses a batch that goes beyond it. Nothing here calls ElevenLabs,
reserves, issues or settles; a translation order carries `makestate.AI_LABEL`.

* `build(...)`: a pure function. It raises (and so nothing is ever written) for an order whose takes' characters exceed
  the room it was given, a take beyond `eleven.MAX_ROUND`, an `owner:` reason or an unlabelled translation. Its
  `max_credits` is the room itself, the ceiling for the tagged scripts root sends; no number is typed here.
* `write(...)`: atomic and never a rewrite. `order-<NNN>.json` is made exclusively; `order-<NNN>.sha256` beside it records
  the sha256 of the order's bytes, and is what `load` checks the file against.
* `read_all`, `open_order`: read only.
"""
import hashlib
import json
import os
import re
import tempfile
from pathlib import Path

from . import eleven
from .makestate import AI_LABEL

SCHEMA = "eav.narration-order/1"
DIR = "make/narration"
ROLES = ("source", "translation")
KINDS = ("first", "redo")
OWNER_KEYS = frozenset({"by", "quote", "approved", "decision"})
_NAME = re.compile(r"order-(\d{3,})\.json")
_SHA = re.compile(r"[0-9a-f]{64}")


def _dir(root) -> Path:
    return Path(root) / DIR


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _int(v) -> bool:
    return isinstance(v, int) and not isinstance(v, bool)


def _owner_keys(node, where="order") -> list:
    """Every owner field at any depth of the document."""
    found = []
    if isinstance(node, dict):
        for k, v in node.items():
            if str(k).lower() in OWNER_KEYS:
                found.append(f"{where}.{k}")
            found += _owner_keys(v, f"{where}.{k}")
    elif isinstance(node, list):
        for i, v in enumerate(node):
            found += _owner_keys(v, f"{where}[{i}]")
    return found


def room_ceiling(room: dict) -> int:
    """What an order may name: the smaller of what the decision leaves and what the ledger leaves, never below 0."""
    for k in ("allowance", "settled", "open", "ledger_available"):
        if not isinstance(room.get(k), (int, float)) or isinstance(room.get(k), bool):
            raise ValueError(f"room.{k} must be a number, got {room.get(k)!r}")
    return max(0, int(min(room["allowance"] - room["settled"] - room["open"], room["ledger_available"])))


def validate(doc) -> None:
    """ValueError for anything the order's shape does not allow (the writer and the reader both call it)."""
    if not isinstance(doc, dict) or doc.get("schema") != SCHEMA:
        raise ValueError(f"not an {SCHEMA} document")
    owner = _owner_keys(doc)
    if owner:
        raise ValueError(f"a narration order is a work item, never an approval: owner field(s) {', '.join(owner)}")
    for k in ("title_slug", "edition_id", "lang", "target"):
        if not isinstance(doc.get(k), str) or not doc[k].strip():
            raise ValueError(f"order.{k} is required")
    if not _int(doc.get("n")) or doc["n"] < 1:
        raise ValueError("order.n must be a whole number >= 1")
    if doc.get("role") not in ROLES:
        raise ValueError(f"order.role must be one of {ROLES}")
    if doc["role"] == "translation" and doc.get("label") != AI_LABEL:
        raise ValueError(f"a translation order must carry the label {AI_LABEL!r}, got {doc.get('label')!r}")
    if doc["role"] == "source" and doc.get("label") is not None:
        raise ValueError("a source-language order carries no label")
    if doc.get("kind") not in KINDS:
        raise ValueError(f"order.kind must be one of {KINDS}")
    tp = doc.get("takes_plan")
    if (not isinstance(tp, dict) or not isinstance(tp.get("path"), str) or not _SHA.fullmatch(str(tp.get("sha256")))
            or not isinstance(tp.get("job_draft"), str) or not tp["job_draft"]):
        raise ValueError("order.takes_plan needs path, sha256 and job_draft")
    redo_of = doc.get("redo_of")
    if doc["kind"] == "first" and redo_of is not None:
        raise ValueError("a first-take order has no redo_of")
    if doc["kind"] == "redo" and not (isinstance(redo_of, str) and redo_of):
        raise ValueError("a redo order names the job it redoes (redo_of)")
    takes = doc.get("takes")
    if not isinstance(takes, list) or not takes:
        raise ValueError("an order names at least one take")
    seen = set()
    for t in takes:
        if not isinstance(t, dict) or not isinstance(t.get("take_id"), str) or not t["take_id"]:
            raise ValueError("every order take needs a take_id")
        tid = t["take_id"]
        if tid in seen:
            raise ValueError(f"take {tid} is named twice")
        seen.add(tid)
        if not isinstance(t.get("voice"), str) or not t["voice"]:
            raise ValueError(f"take {tid}: voice is required")
        r = t.get("round")
        if not _int(r) or r < 1:
            raise ValueError(f"take {tid}: round must be a whole number >= 1")
        if r > eleven.MAX_ROUND:
            raise ValueError(f"take {tid}: round {r} is over eleven.MAX_ROUND ({eleven.MAX_ROUND} takes; one more needs the owner's own words)")
        if not _int(t.get("chars_untagged")) or t["chars_untagged"] < 0:
            raise ValueError(f"take {tid}: chars_untagged must be a whole number >= 0")
        reason = t.get("reason")
        if not isinstance(reason, str) or not reason:
            raise ValueError(f"take {tid}: a reason is required")
        if reason.startswith("owner:"):
            raise ValueError(f"take {tid}: reason {reason!r} is the owner's; make never writes an owner: reason")
        if doc["kind"] == "first" and reason != "first":
            raise ValueError(f"take {tid}: a first-take order carries the reason 'first'")
        if doc["kind"] == "redo" and (not reason.startswith("auto:") or r < 2):
            raise ValueError(f"take {tid}: a redo is round >= 2 with an auto: reason")
    room = doc.get("room")
    if not isinstance(room, dict):
        raise ValueError("order.room is required")
    ceiling = room_ceiling(room)
    if not _int(doc.get("max_credits")) or doc["max_credits"] != ceiling:
        raise ValueError(f"order.max_credits {doc.get('max_credits')!r} is not the room {ceiling} its own room figures leave")
    total = sum(t["chars_untagged"] for t in takes)
    if total > doc["max_credits"]:
        raise ValueError(f"the order names {total} characters, over its room of {doc['max_credits']}")
    if not _SHA.fullmatch(str(doc.get("quote_sha256"))):
        raise ValueError("order.quote_sha256 must be the decided quote's sha256")
    pauses = doc.get("pauses")
    if pauses is not None and (not isinstance(pauses, dict) or not all(
            isinstance(v, (int, float)) and not isinstance(v, bool) for v in pauses.values())):
        raise ValueError("order.pauses is the style pack's pacing.pauses (numbers) or null")


def _numbers(root) -> list:
    d = _dir(root)
    if not d.is_dir():
        return []
    out = []
    for p in d.iterdir():
        m = re.fullmatch(r"order-(\d{3,})\.(?:json|sha256)", p.name)
        if m:
            out.append(int(m.group(1)))
    return sorted(set(out))


def next_number(root) -> int:
    return max(_numbers(root), default=0) + 1


def _rel(root, p: Path) -> str:
    try:
        return p.resolve().relative_to(Path(root).resolve()).as_posix()
    except ValueError:
        return str(p)


def build(root, lang, role, target, kind, takes_plan_path, takes, redo_of, room, quote_sha, pauses=None) -> dict:
    """The order document. `takes`: [{"take_id", "round", "reason"}] (voice and characters come from the takes plan).
    `room`: narrbudget.room's figures. ValueError, writing nothing, as the module docstring lists."""
    root = Path(root)
    p = Path(takes_plan_path)
    p = p if p.is_absolute() else root / p
    plan_bytes = p.read_bytes()
    plan = json.loads(plan_bytes)
    if plan.get("schema") != eleven.PLAN_SCHEMA:
        raise ValueError(f"{p} is not an {eleven.PLAN_SCHEMA} takes plan")
    known = {t["take_id"]: t for t in list(plan.get("takes") or []) + list(plan.get("frames") or [])}
    rows = []
    for t in takes or []:
        tid = t.get("take_id")
        if tid not in known:
            raise ValueError(f"take {tid!r} is not in {p}")
        e = known[tid]
        if "chars_untagged" in t and t["chars_untagged"] != e["chars"]:
            raise ValueError(f"take {tid}: chars_untagged {t['chars_untagged']} is not the plan's {e['chars']}")
        rows.append({"take_id": tid, "voice": e["voice"], "round": t.get("round"),
                     "chars_untagged": e["chars"], "reason": t.get("reason")})
    ceiling = room_ceiling(room)
    total = sum(r["chars_untagged"] for r in rows)
    if total > ceiling:
        raise ValueError(f"the takes total {total} characters, over the room of {ceiling} credits "
                         f"(allowance {room['allowance']} less settled {room['settled']} and open {room['open']}, "
                         f"ledger available {room['ledger_available']}): no order is written over the room")
    doc = {"schema": SCHEMA, "n": next_number(root), "title_slug": plan.get("title_slug"),
           "edition_id": plan.get("edition_id"), "lang": lang, "role": role,
           "label": AI_LABEL if role == "translation" else None, "target": target, "kind": kind,
           "takes_plan": {"path": _rel(root, p), "sha256": sha256_bytes(plan_bytes), "job_draft": plan.get("job_draft")},
           "redo_of": redo_of, "takes": rows, "max_credits": ceiling,
           "room": {k: room[k] for k in ("allowance", "settled", "open", "ledger_available")},
           "pauses": dict(pauses) if pauses else None, "quote_sha256": quote_sha}
    validate(doc)
    return doc


def _exclusive(path: Path, data: bytes) -> bool:
    """Create `path` with `data` atomically and only if it does not exist (temp file, fsync, hard link)."""
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=f".{path.name}.")
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
        try:
            os.link(tmp, path)
        except FileExistsError:
            return False
        return True
    finally:
        os.unlink(tmp)


def write(root, doc) -> tuple:
    """(path, sha256): the order at the next free number. An existing order file is never rewritten."""
    d = _dir(root)
    d.mkdir(parents=True, exist_ok=True)
    for _ in range(64):
        n = next_number(root)
        out = dict(doc, n=n)
        validate(out)
        data = (json.dumps(out, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode("utf-8")
        sha = sha256_bytes(data)
        # the sidecar claims the number first, so a crash between the two files never frees it for a rewrite
        if not _exclusive(d / f"order-{n:03d}.sha256", (sha + "\n").encode("ascii")):
            continue
        if _exclusive(d / f"order-{n:03d}.json", data):
            return d / f"order-{n:03d}.json", sha
    raise ValueError(f"no free order number under {d}")


def load(path) -> tuple:
    """(doc, sha256) of an order file, checked against the sha256 recorded when it was written (the `.sha256` beside it)
    and validated. ValueError on a missing record, any mismatch or an invalid document."""
    p = Path(path)
    try:
        data = p.read_bytes()
    except OSError as e:
        raise ValueError(f"order {p}: {e}")
    sha = sha256_bytes(data)
    rec = p.with_suffix(".sha256")
    try:
        recorded = rec.read_text(encoding="ascii").strip()
    except (OSError, ValueError):
        raise ValueError(f"order {p} has no recorded sha256 ({rec.name}): only an order make wrote can be used")
    if recorded != sha:
        raise ValueError(f"order {p} does not match the sha256 make recorded for it ({recorded[:12]} recorded, "
                         f"{sha[:12]} found): it was edited after it was written")
    try:
        doc = json.loads(data)
    except ValueError as e:
        raise ValueError(f"order {p} is not JSON: {e}")
    validate(doc)
    return doc, sha


def read_all(root) -> list:
    """[(doc, sha256)] of every valid recorded order under the root, by number. An order that fails `load` is skipped."""
    d = _dir(root)
    out = []
    if not d.is_dir():
        return out
    for p in sorted(d.iterdir(), key=lambda q: q.name):
        if _NAME.fullmatch(p.name):
            try:
                out.append(load(p))
            except ValueError:
                continue
    return sorted(out, key=lambda x: x[0]["n"])


def _imported(rec, doc) -> dict:
    """{take_id: at of its latest import} for the takes of this order's takes plan that an `import takes_checked` filed."""
    events = (rec.data.get("events") if rec is not None else None) or []
    job_ok = {e["detail"].get("job_id") for e in events if e.get("stage") == "cli" and e.get("result") == "job_target"
              and e["detail"].get("takes_plan_sha256") == doc["takes_plan"]["sha256"]}
    got = {}
    for e in events:
        if e.get("stage") == "import" and e.get("result") == "takes_checked" and e["detail"].get("job_id") in job_ok:
            for tid in e["detail"].get("takes") or {}:
                got[tid] = max(got.get(tid, ""), e.get("at") or "")
    return got


def complete(doc, sha, ledger_rows, rec) -> bool:
    """Every take of the order is settled under this order and filed by an import made after its settle."""
    imported = _imported(rec, doc)
    for t in doc["takes"]:
        rows = [r for r in ledger_rows if r.get("order_sha256") == sha and r.get("take_id") == t["take_id"]
                and r.get("status") == "generated"]
        if not rows:
            return False
        settled = max(r.get("settled_at") or "" for r in rows)
        if t["take_id"] not in imported or imported[t["take_id"]] < settled:
            return False
    return True


def open_order(root, ledger_rows, rec):
    """The latest order whose takes are not all settled and imported: its document plus `order_sha256` and `order_path`
    (not part of the file); None when there is none."""
    for doc, sha in reversed(read_all(root)):
        if not complete(doc, sha, ledger_rows, rec):
            return dict(doc, order_sha256=sha, order_path=str(_dir(root) / f"order-{doc['n']:03d}.json"))
    return None
