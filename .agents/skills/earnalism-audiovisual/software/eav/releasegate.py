"""The release decision of one master: PASS, HOLD or FAIL (references/release-compliance.md).

`decide(title_root, film_path)` recomputes eleven mandatory gates from the title's own records and writes
`release/decision-<12 hex>.json` (schema eav.release-decision/1). It takes no status from its caller. `verify_decision`
is the pure check other code calls before it does anything with a film: it recomputes the same gates from the records as
they are now and accepts only a current PASS for the exact master bytes. A decision written by hand therefore proves
nothing: only the records can produce a PASS.

Fail closed: a missing file, an unknown value, an "unverified" and an open item are HOLD; a record that shows a
violation is FAIL. A PASS is not a publication, not a legal opinion and not a worldwide guarantee: it covers the active
regions of contracts/publication-policy.json only, and publishing still needs the owner's release decision.
No network, no provider call, no secret; `decide` writes one file under the title root.
"""
from __future__ import annotations

import hashlib
import html
import json
import re
import os
import stat
import uuid
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import unquote, urlsplit

SCHEMA = "eav.release-decision/1"
CLEARANCE_SCHEMA = "eav.script-clearance/1"
ASSETS_SCHEMA = "eav.asset-rights/1"
DISCLOSURE_SCHEMA = "eav.disclosure/1"
NARRATION_SCHEMA = "eav.narration-verification/1"
RULES = 14                      # allowlist: every PASS needs a registered, hash-bound review record (rules 14: a PASS needs the exact wording read by a person or independent reviewer; open lists hold); older decisions are stale
POLICY = "contracts/publication-policy.json"
REPO = "@repo/"
GATES = ("prove.verdict", "script.facts", "script.originality", "script.ownership", "assets.rights", "voice.licence",
         "music.licence", "sound.licence", "narration.verification", "regions.eligibility", "disclosure.attribution")
STATUSES = ("PASS", "HOLD", "FAIL")
CLEARANCE_DECISIONS = ("editorial_approval", "factual_verification", "originality", "ownership", "legal_release")
ASSET_KINDS = ("visual", "data", "script", "book", "translation", "dataset", "image", "footage",
               "font", "model", "texture", "weights", "software", "voice", "music", "sound", "thumbnail", "metadata")
ASSET_FIELDS = ("id", "kind", "used_in", "source_url", "licence", "licence_evidence", "commercial_use", "regions",
                "attribution", "ai_generated")
HEARERS = ("listener", "audio_model")
ORIGINS = ("human_authored", "ai_generated", "ai_assisted", "script_synthesised", "third_party_licensed", "third_party_published_conditions", "public_domain")
OWNERSHIP_CLAIMS = ("none_asserted", "owner_authorised_use", "licensed_use", "dedicated_cc0", "exclusive_owned")
MODEL_MADE = ("ai_generated", "ai_assisted")          # origins that need the full model-output evidence below
SOUND_KINDS = ("music", "sound")
CONTENT_ID_RESULTS = ("no_match", "match", "inconclusive")
MONETISATION_VALUES = ("eligible_assessed", "not_requested", "not_eligible")       # CR5-02: a closed set
CONTENT_ID_METHODS = ("platform_checks", "limited_corpus_scan")                      # CR5-03: a typed method
# CR7-09: why Content ID can be not applicable on a platform. not_a_destination is checked against the publication contract's
# destinations; platform_has_no_matching_system names a documented platform fact and needs a registered record for it.
NOT_APPLICABLE_REASONS = ("not_a_destination", "platform_has_no_matching_system")
PLATFORMS = ("youtube", "instagram")
GENERATION_KEYS = ("model", "revision", "weight_sha256", "seed", "prompt", "steps", "output_sha256")
OPEN_WEIGHT_BASIS = "open_weights_no_extra_output_commercial_restriction_identified"
_SHA = re.compile(r"^[0-9a-f]{64}$")
MANIFEST_NAME = ".media.json"
def _canonical_repo(module_file):
    """Anchor supported canonical/mirror installs to the canonical skill, never a nearby policy."""
    module = Path(module_file).resolve()
    suffix = Path("skills/earnalism-audiovisual/software/eav/releasegate.py")
    if module.parts[-len(suffix.parts):] != suffix.parts:
        return None
    repo = module.parents[len(suffix.parts) - 1]
    if repo.name == ".agents":
        repo = repo.parent
    canonical = repo / suffix
    if repo.name == ".agents" or not canonical.is_file() or canonical.resolve() != canonical:
        return None
    return repo


_TRUSTED_REPO = _canonical_repo(__file__)


class Refused(ValueError):
    """`decide` cannot run at all (no film file, no policy file)."""


def _sha_file(path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def decision_sha256(doc: dict) -> str:
    body = {k: v for k, v in doc.items() if k != "decision_sha256"}
    return hashlib.sha256(json.dumps(body, sort_keys=True, ensure_ascii=False,
                                     separators=(",", ":")).encode("utf-8")).hexdigest()


def find_repo_root(start):
    # A title-local file must never replace the integration owner's policy.
    return _TRUSTED_REPO if _TRUSTED_REPO is not None and (_TRUSTED_REPO / POLICY).is_file() else None


class _Reader:
    """Reads files under the title root (or `@repo/` paths under the repository) and remembers each one's sha256."""

    def __init__(self, root: Path, repo):
        self.root, self.repo, self.seen = Path(root).resolve(), Path(repo).resolve() if repo is not None else None, {}
        self.signatures = {}
        self.context = frozenset(GATES)   # the gates whose judgement is being made; rules 14: each file read is theirs
        self.used = {}                    # path -> the gates that read it (only a PASS gate's files are wording to read)
        self.cited = set()                # paths cited as evidence (a cited file that is not text has to be opened)
        self.in_force = None              # the contract version in force, as a path under the title
        self.film_sha = None          # the exact master's sha256, set by _compute; platform checks bind to it
        self.unchecked = set()        # evidence cited by a decision that is not a record of a registered schema (CR6-09)
        self.title_id = None          # the id the title declares (rights/assets.json "title"); never the folder name
        self.now = None               # the decision's clock (an aware datetime); reviewed_at may not be later than a day after it
        self.relied = {}              # (path, item) -> the registered record a PASS rests on (records_relied_on)
        self.parsed = set()           # gate records read as JSON by the gate itself (everything else seen is hash-only)
        self.cid_not_destination = set()   # (asset id, platform) Content ID entries that claim "not a destination"
        self.producer = None          # the producer the title declares (rights/assets.json top-level producer); records must name it
        self.manifest_index = {}      # sha256 -> [(file a .media.json entry names, a media-push store manifest?)] (CR8-05, CR9-05)
        self.sha_owners = {}          # sha256 -> the ids of the asset rows that claim it (CR9-05)
        self.hash_only_rows = set()   # rows whose bytes are deliberately not held: recorded, and they hold (CR8-05)
        self.asset_kinds = {}         # asset id or sha256 -> kind (the uses a review of that asset has to cover, rules 10)
        self.exempted = set()         # (item, source sha256, text) verified quotations (rules 14)
        self.captures = {}            # sha256 -> the licence/page paths an asset row binds to a source_url and a fetch time (RC11-01)
        self.distribution_territories = None   # "worldwide" or the territories of the destinations (set by the contract layer)
        self.relied_cites = {}        # (record path, item) -> the files that record cites (person_must_read)
        self.attested = {}            # row id -> the file its sha256 is attested by (person_must_read)
        self.twins = {}               # row id -> (declared twin id, why that is not accepted or None) (CR10-01)
        self.dup_ids = set()          # asset row ids that appear more than once (CR10-01)
        self.clause_files = {}        # row id -> the licence page and every file its reviews cite (person_must_read)
        self.label_page = None        # the platform-label page, when one is required (person_must_read)

    @contextmanager
    def for_gates(self, *gates):
        before, self.context = self.context, frozenset(gates)
        try:
            yield
        finally:
            self.context = before

    def cite(self, rel, artifact=False):
        """`artifact`: a file reference of the publication contract, where audio and video are the work itself."""
        if not (artifact and isinstance(rel, str) and rel.lower().endswith(_AV)):
            self.cited.add(rel)

    @staticmethod
    def signature(path):
        s = path.stat()
        return (s.st_dev, s.st_ino, s.st_size, s.st_mtime_ns, s.st_ctime_ns)

    def path(self, rel: str):
        if not isinstance(rel, str) or not rel:
            return None
        base, name = (self.repo, rel[len(REPO):]) if rel.startswith(REPO) else (self.root, rel)
        if base is None:
            return None
        p = (base / name).resolve()
        try:
            p.relative_to(base)
        except ValueError:
            return None
        return p if p.is_file() else None

    def note(self, rel: str) -> bool:
        p = self.path(rel)
        if p is None:
            return False
        before = self.signature(p)
        self.used.setdefault(rel, set()).update(self.context)
        if rel in self.seen:
            if self.signatures[rel] != (str(p), before):
                raise Refused("evidence changed during verification; retry with stable records")
            return True
        digest = _sha_file(p)
        if before != self.signature(p):
            raise Refused("evidence changed while it was being read")
        self.seen[rel] = digest
        self.signatures[rel] = (str(p), before)
        return True

    def stable(self):
        for rel, old in self.signatures.items():
            p = self.path(rel)
            if p is None or (str(p), self.signature(p)) != old:
                raise Refused("evidence changed during verification: " + rel)

    def json(self, rel: str, schema: str):
        """(document, None) or (None, reason)."""
        if not self.note(rel):
            return None, f"{rel} does not exist"
        try:
            raw = self.path(rel).read_bytes()
            if hashlib.sha256(raw).hexdigest() != self.seen[rel]:
                raise Refused("JSON evidence changed while it was being read")
            from .publication_contract import _strict_pairs
            doc = json.loads(raw, object_pairs_hook=_strict_pairs)     # RC14-06: a duplicate key hides a value
        except (OSError, ValueError, RecursionError):
            return None, f"{rel} is not readable JSON (or repeats a key)"
        if not isinstance(doc, dict) or doc.get("schema") != schema:
            return None, f"{rel} is not a {schema} record"
        self.parsed.add(rel)
        return doc, None


@contextmanager
def _safe_directory(root, relative):
    """Pin each output directory with openat/O_NOFOLLOW; never follow a title symlink."""
    parts = Path(relative).parts
    if Path(relative).is_absolute() or any(p in (".", "..") for p in parts):
        raise Refused("unsafe output directory")
    fd = None
    try:
        fd = os.open(Path(root).resolve(), os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
        for part in parts:
            try:
                os.mkdir(part, 0o700, dir_fd=fd)
            except FileExistsError:
                pass
            child = os.open(part, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=fd)
            os.close(fd)
            fd = child
    except OSError as exc:
        if fd is not None:
            os.close(fd)
        raise Refused("output directory is unavailable or a symbolic link") from exc
    try:
        yield fd
    finally:
        os.close(fd)


def _write_once(root, relative, raw, mode=0o400):
    """Create private content once; an existing regular file must contain identical bytes."""
    rel = Path(relative)
    with _safe_directory(root, rel.parent) as directory:
        try:
            fd = os.open(rel.name, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, mode, dir_fd=directory)
        except FileExistsError:
            try:
                fd = os.open(rel.name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=directory)
                with os.fdopen(fd, "rb") as handle:
                    st = os.fstat(handle.fileno())
                    if not stat.S_ISREG(st.st_mode) or st.st_nlink != 1 or handle.read(len(raw) + 1) != raw:
                        raise Refused("existing private evidence is not the same regular file")
            except OSError as exc:
                raise Refused("existing evidence is unavailable or a symbolic link") from exc
        else:
            with os.fdopen(fd, "wb") as handle:
                handle.write(raw); handle.flush(); os.fsync(handle.fileno())
        os.fsync(directory)


def _atomic_record(root, relative, raw):
    rel = Path(relative)
    with _safe_directory(root, rel.parent) as directory:
        name = ".record-" + uuid.uuid4().hex
        fd = os.open(name, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600, dir_fd=directory)
        try:
            with os.fdopen(fd, "wb") as handle:
                handle.write(raw); handle.flush(); os.fsync(handle.fileno())
            os.replace(name, rel.name, src_dir_fd=directory, dst_dir_fd=directory)
            os.fsync(directory)
        finally:
            try:
                os.unlink(name, dir_fd=directory)
            except FileNotFoundError:
                pass


def _gate(gid, status, evidence, open_items):
    return {"id": gid, "status": status, "evidence": sorted(set(evidence)), "open": list(open_items)}


def _worst(statuses) -> str:
    return "FAIL" if "FAIL" in statuses else "HOLD" if "HOLD" in statuses else "PASS"


def _decision(reader, block, name, src, subject=None, synthetic=False):
    """One judged decision -> (status, open items). PASS needs who, when, evidence on disk, nothing open and (rules 7) a
    registered, hash-bound review record that says PASS for this item, subject and title: `subject` names them (decision,
    plus script_sha256, asset_sha256, master_sha256, scope_sha256 or narration_sha256). Prose counts for nothing.
    Rules 8: `by` and `at` have their types (text, an ISO date-time with a zone), the record's reviewer must be the block's
    `by`, and every string in the block is scanned (`synthetic` blocks are the gate's own, with no author of their own)."""
    from . import publication_contract
    if not isinstance(block, dict) or block.get("status") not in STATUSES:
        return "HOLD", [f"{name}: no decision recorded in {src}"]
    listed = block.get("open")
    opens = [f"{name}: {x}" for x in listed] if isinstance(listed, list) else [f"{name}: its open list is missing"]
    if block["status"] == "FAIL":
        return "FAIL", opens or [f"{name}: recorded as FAIL"]
    status = block["status"]
    if not synthetic and (not _text(block.get("by")) or publication_contract._review_time(block.get("at")) is None):
        status, opens = "HOLD", opens + [f"{name}: who decided (text) and when (an ISO date-time with a zone) is not recorded"]
    evidence = block.get("evidence")
    if not isinstance(evidence, list) or not evidence:
        status, opens = "HOLD", opens + [f"{name}: no evidence file is named"]
    else:
        for rel in evidence:
            name_or_path = rel.get("path") if isinstance(rel, dict) else rel
            if isinstance(name_or_path, str):
                reader.cite(name_or_path)
            if not isinstance(name_or_path, str) or not reader.note(name_or_path) \
                    or (isinstance(rel, dict) and reader.seen.get(name_or_path) != rel.get("sha256")):
                status, opens = "HOLD", opens + [f"{name}: evidence {rel} does not exist"]
    if status == "PASS" and not synthetic:        # CR8-09: every string of a PASS block, extra keys included
        trips = publication_contract.tripwire(_scan_view({k: v for k, v in block.items() if k != "evidence"}))
        if trips:
            status, opens = "HOLD", opens + [f"{name}: {w}: {why}, which cannot sit under a PASS" for w, why in trips[:4]]
    unchecked = []
    if isinstance(evidence, list) and evidence:
        subject = dict(subject or {"decision": name})
        if not synthetic:
            subject.setdefault("by", block.get("by"))
        refusals, unchecked = publication_contract.evidence_refusals(reader, evidence, subject)
        if status == "PASS" and refusals:
            status, opens = "HOLD", opens + [f"{name}: PASS refused, {why}" for why in refusals]
    if status == "PASS" and opens:
        status = "HOLD"                       # a PASS with open items is not a PASS
    if status != "PASS" and unchecked:
        opens = opens + [f"{name}: evidence content not machine-checked: {', '.join(map(str, unchecked))}"]
    return status, opens


def _made_here(row):
    """CR10-08d: a null source_url is allowed only for a row whose origin says a model or the title's own pipeline made it,
    and only when it carries the generator identity the schema requires of that origin (a hash-bound generation_record for a
    model-made row, a hash-bound generating_script for a script-synthesised one). Licence evidence is required of every row."""
    if "source_url" not in row or row["source_url"] is not None:
        return False
    origin = row.get("origin")
    ref = row.get("generation_record") if origin in MODEL_MADE else row.get("generating_script") if origin == "script_synthesised" \
        else None
    return isinstance(ref, dict) and _text(ref.get("path")) and _SHA.match(str(ref.get("sha256"))) is not None


def _used_in_ok(value):
    return _text(value) or (isinstance(value, list) and bool(value) and all(_text(x) for x in value))


def _url_ok(value):
    try:
        u = urlsplit(value) if isinstance(value, str) else None
    except ValueError:
        return False
    return u is not None and u.scheme in ("http", "https") and bool(u.netloc) and not re.search(r"\s", value)


def _twin_problem(row, twin, by_id, counts):
    """CR10-01: why `row` may not be taken as the same asset as `twin`; None when it may. The twin must exist exactly once,
    be a different row that is not itself a twin, and have the same bytes, kind, source_url and licence_evidence."""
    if not isinstance(twin, str) or twin == row.get("id"):
        return "it names no other row"
    other = by_id.get(twin)
    if other is None or counts.get(twin) != 1:
        return f"{twin} does not exist exactly once"
    if other.get("same_asset_as") is not None:
        return f"{twin} is itself a twin"
    for key in ("sha256", "kind", "source_url", "licence_evidence"):
        if other.get(key) != row.get(key):
            return f"{twin} has another {key}"
    return None


def _asset_problems(reader, row):
    """(status, open items) of one asset row."""
    ident = row.get("id") if isinstance(row, dict) else None
    if not isinstance(row, dict) or not _text(ident) or row.get("kind") not in ASSET_KINDS:
        return "HOLD", ["an asset row has no id or no known kind"]
    opens, status = [], "PASS"
    missing = [k for k in ASSET_FIELDS if k not in row]
    if missing:
        status, opens = "HOLD", [f"{ident}: missing {', '.join(missing)}"]
    generation = row.get("generation")
    for name, listed in (("open", row.get("open")),                  # rules 14 (L5): an open item cannot sit under a PASS
                         ("generation.open", generation.get("open") if isinstance(generation, dict) else None)):
        if listed not in (None, [], ""):
            status, opens = "HOLD", opens + [f"{ident}: its {name} list is not empty"]
    use = row.get("commercial_use")
    if use == "no":
        return "FAIL", opens + [f"{ident}: its licence does not allow commercial use"]
    if use != "yes":
        status, opens = "HOLD", opens + [f"{ident}: commercial use is {use if use else 'not recorded'}"]
    if not _text(row.get("licence")):
        status, opens = "HOLD", opens + [f"{ident}: no licence recorded (text)"]
    from . import publication_contract
    # CR8-09: every string of the row, lists and extra keys included, and the keys too; a row that trips holds until reworded
    for where, why in publication_contract.tripwire(_scan_view(row))[:6]:
        status, opens = "HOLD", opens + [f"{ident}: {where}: {why}, which cannot sit under a PASS"]
    ev = row.get("licence_evidence")
    for ref in (ev, row.get("generation_record"), row.get("generating_script")):
        if isinstance(ref, dict) and isinstance(ref.get("path"), str):
            reader.cite(ref["path"])
    for field, value in (("licence_evidence.fetched_at", ev.get("fetched_at") if isinstance(ev, dict) else None),
                         ("licence_read_at", row.get("licence_read_at"))):          # RC12-05: nothing was read tomorrow
        if publication_contract.after_clock(value, reader.now):
            status, opens = "HOLD", opens + [f"{ident}: {field} is later than the decision clock"]
    if not isinstance(ev, dict) or not _SHA.match(str(ev.get("sha256"))) or not reader.note(str(ev.get("path") or "")):
        status, opens = "HOLD", opens + [f"{ident}: the licence page as read is not on file with its hash"]
    elif reader.seen[ev["path"]] != ev["sha256"]:
        status, opens = "HOLD", opens + [f"{ident}: the licence evidence file changed since it was recorded"]
    if not _SHA.match(str(row.get("sha256"))):
        # made material: the generation receipt itself must be on file and still be the bytes that were recorded
        rec = row.get("generation_record")
        if not isinstance(rec, dict) or not _SHA.match(str(rec.get("sha256"))) or not reader.note(str(rec.get("path") or "")):
            status, opens = "HOLD", opens + [f"{ident}: neither a sha256 nor a generation record on file with its hash"]
        elif reader.seen[rec["path"]] != rec["sha256"]:
            status, opens = "HOLD", opens + [f"{ident}: its generation record changed since it was recorded"]
    if not isinstance(row.get("ai_generated"), bool):
        status, opens = "HOLD", opens + [f"{ident}: ai_generated is not stated"]
    for field, ok, what in (("used_in", _used_in_ok(row.get("used_in")), "a text or a list of texts"),
                            ("source_url", _url_ok(row.get("source_url")) or _made_here(row),
                             "an http(s) URL string (null only for a model-made or pipeline-made row that names its generator)"),
                            ("attribution", row.get("attribution") is None or isinstance(row.get("attribution"), str),
                             "a string or null")):                    # CR9-08: a wrong type is a type error, not "no credit"
        if field in row and not ok:
            status, opens = "HOLD", opens + [f"{ident}: {field} is not {what} (type error)"]
    if ident in reader.dup_ids:
        status, opens = "HOLD", opens + [f"{ident}: the id is used by more than one asset row"]
    twin_why = reader.twins.get(ident, (None, None))[1]
    if twin_why:
        status, opens = "HOLD", opens + [f"{ident}: same_asset_as is not accepted: {twin_why}"]
    if _SHA.match(str(row.get("sha256"))):         # CR8-05, CR9-05: a hash nothing attests is a declared string
        owners = reader.sha_owners.get(row["sha256"], set())
        if len(owners) > 1:
            status, opens = "HOLD", opens + [f"{ident}: its sha256 is claimed by different assets ({', '.join(sorted(owners))})"]
        how = _attestation(reader, row)
        if row.get("bytes_held") is False:
            reader.hash_only_rows.add(f"asset:{ident}:{row['sha256']}")
            status, opens = "HOLD", opens + [f"{ident}: its bytes are deliberately not held, so its sha256 is attested by nothing"]
        elif how == "hash_only":
            reader.hash_only_rows.add(f"asset:{ident}:{row['sha256']}")
            status, opens = "HOLD", opens + [f"{ident}: its bytes are listed by a media store manifest but are not held here, so its "
                                              "sha256 is hash-only evidence"]
        elif how is None:
            status, opens = "HOLD", opens + [f"{ident}: its sha256 is not attested (it is not the hash of an existing file the row "
                                              "names (file) or that a .media.json entry under the title names)"]
    # rules 7: every row, of every kind, rests on a registered review record bound to its own bytes (item asset_rights)
    subject_sha = row.get("sha256") if _SHA.match(str(row.get("sha256"))) else (
        row["generation_record"].get("sha256") if isinstance(row.get("generation_record"), dict) else None)
    rights, _ = _decision(reader, {"status": "PASS", "by": "the asset_rights record", "at": "recorded", "open": [],
                                   "evidence": row.get("rights_review_evidence")}, ident + " asset_rights", "rights/assets.json",
                          {"decision": "asset_rights", "asset": ident, "asset_sha256": subject_sha}, synthetic=True)
    if rights != "PASS":
        status, opens = "HOLD", opens + [f"{ident}: no registered review record says PASS for asset_rights of this asset "
                                          "(rights_review_evidence)"] + [x for x in _ if "PASS refused" in x or "does not exist" in x][:6]
    o_status, o_opens = _origin_problems(reader, row, ident)
    return _worst([status, o_status]), opens + o_opens


_PATHLIKE = ("path", "url", "source_url", "sha256", "key", "file")
_PLAIN_PATH = re.compile(r"^[A-Za-z0-9_@.+=,~%-]+(?:/[A-Za-z0-9_@.+=,~%-]+)*$")


def _really_pathlike(key, value):
    """CR9-03: a path-like key is skipped by the free-text scan only when its value truly is a 64-hex hash (sha256), an
    http(s) URL without whitespace (url, source_url) or a plain path without whitespace (path, file, key)."""
    if not isinstance(value, str) or value != value.strip():
        return False
    if key == "sha256":
        return _SHA.fullmatch(value) is not None
    if key in ("url", "source_url"):
        try:
            u = urlsplit(value)
        except ValueError:
            return False
        return u.scheme in ("http", "https") and bool(u.netloc) and not re.search(r"\s", value)
    return _PLAIN_PATH.fullmatch(value) is not None and ("/" in value or re.search(r"\.[A-Za-z0-9]{1,8}$", value) is not None)


def _scan_view(node, depth=0):
    """A copy of `node` without path-like keys whose value really is a path, URL or hash, so the free-text scan reads words,
    not file names; text under such a key is scanned (iterative depth cap). CR10-03: a path-like value that carries a negative
    word other than DRAFT is kept, and so scanned."""
    from . import publication_contract
    if depth > 64:
        return "nested too deep"
    if isinstance(node, dict):
        return {k: _scan_view(v, depth + 1) for k, v in node.items()
                if not (k in _PATHLIKE and _really_pathlike(k, v) and not publication_contract.negative_in_path(v))}
    if isinstance(node, list):
        return [_scan_view(v, depth + 1) for v in node]
    return node


def _file_state(reader, rel, sha):
    """'held' (a plain file inside the title that hashes to `sha`), 'mismatch', or 'missing' (absent, unsafe or not in the title)."""
    if not isinstance(rel, str) or not rel or rel.startswith(("/", REPO)) or "\\" in rel or ".." in Path(rel).parts:
        return "missing"
    cur = reader.root
    for part in Path(rel).parts:
        cur = cur / part
        if cur.is_symlink():
            return "missing"
    if not reader.note(rel):
        return "missing"
    return "held" if reader.seen.get(rel) == sha else "mismatch"


def _attestation(reader, row):
    """CR9-05: 'held' when the hash is the actual hash of a file inside the title that the row (`file`) or a `.media.json`
    entry names; 'hash_only' when only a media-push store manifest lists it for bytes not held here; None otherwise."""
    sha = row["sha256"]
    named = row.get("file")
    named = named.get("path") if isinstance(named, dict) else named
    if isinstance(named, str) and _file_state(reader, named, sha) == "held":
        reader.attested[str(row.get("id"))] = named
        return "held"
    listed = False
    for rel, store in reader.manifest_index.get(sha, ()):
        state = _file_state(reader, rel, sha)
        if state == "held":
            reader.attested[str(row.get("id"))] = rel
            return "held"
        listed = listed or (store and state == "missing")
    return "hash_only" if listed else None


_STORE_KEY = re.compile(r"^media/sha256/([0-9a-f]{2})/([0-9a-f]{64})(\.[a-z0-9]+)?$")


def _store_manifest(doc):
    """True when `doc` is a manifest as media-push writes it (eav.media-manifest/1, entries with their store key)."""
    files = doc.get("files") if isinstance(doc, dict) else None
    if not isinstance(doc, dict) or doc.get("schema") != "eav.media-manifest/1" or not isinstance(files, dict):
        return False
    for name, e in files.items():
        m = _STORE_KEY.fullmatch(str(e.get("key"))) if isinstance(e, dict) else None
        if not isinstance(name, str) or not m or m.group(2) != e.get("sha256") or type(e.get("bytes")) is not int:
            return False
    return True


def _manifest_index(root):
    """sha256 -> [(relative file the entry names, store manifest?)] of the `.media.json` manifests under the title (bounded,
    never following a link). Nothing is hashed here; an entry attests only when its file hashes to it (CR9-05). A manifest
    under media/ is read only as the media-push store manifest."""
    found, count, entries = {}, 0, 0
    root = Path(root)
    for dirpath, dirnames, filenames in os.walk(root, followlinks=False):
        dirnames[:] = [d for d in dirnames if not os.path.islink(os.path.join(dirpath, d))]
        if MANIFEST_NAME in filenames:
            count += 1
            try:
                p = Path(dirpath, MANIFEST_NAME)
                if p.is_symlink() or p.stat().st_size > 8 * 1024 * 1024:
                    continue
                from .publication_contract import _strict_pairs
                doc = json.loads(p.read_bytes(), object_pairs_hook=_strict_pairs)
                files = doc.get("files")
            except (OSError, ValueError, RecursionError, AttributeError):
                continue
            store = _store_manifest(doc)
            folder = Path(dirpath).relative_to(root)
            if folder.parts[:1] == ("media",) and not store:
                continue
            for name, entry in (files.items() if isinstance(files, dict) else []):
                entries += 1
                if entries > 100000:
                    return found
                if isinstance(name, str) and name and "/" not in name and "\\" not in name and not name.startswith(".") \
                        and isinstance(entry, dict) and isinstance(entry.get("sha256"), str) and _SHA.fullmatch(entry["sha256"]):
                    found.setdefault(entry["sha256"], []).append(((folder / name).as_posix(), store))
        if count > 500:
            break
    return found


def _bound_file(reader, ident, what, entry):
    """Open items when `entry` ({path, sha256}) is not a file on record with that hash, still unchanged."""
    if isinstance(entry, dict) and isinstance(entry.get("path"), str):
        reader.cite(entry["path"])
    if not isinstance(entry, dict) or not _SHA.match(str(entry.get("sha256"))) or not reader.note(str(entry.get("path") or "")):
        return [f"{ident}: {what} is not on file with its hash"]
    if reader.seen[entry["path"]] != entry["sha256"]:
        return [f"{ident}: {what} changed since it was recorded"]
    return []


def _text(value) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _generation_problems(reader, ident, rec, output_sha256=None):
    """Check the actual model receipt, not a licence label or a candidate revision."""
    p = reader.path(str(rec.get("path") or "")) if isinstance(rec, dict) else None
    try:
        raw = p.read_bytes() if p else b""
        if hashlib.sha256(raw).hexdigest() != (rec.get("sha256") if isinstance(rec, dict) else None):
            return [f"{ident}: the generation record changed since it was recorded"]
        doc = json.loads(raw)
    except (OSError, ValueError, RecursionError):
        doc = None
    if not isinstance(doc, dict):
        return [f"{ident}: the generation record is not a readable JSON object"]
    if "model" not in doc and "repo" in doc:
        doc = {**doc, "model": doc["repo"]}
    bad = [k for k in GENERATION_KEYS if doc.get(k) in (None, "", [], {})]
    weights = doc.get("weight_sha256")
    if not isinstance(weights, dict) or not weights or any(
            not _text(name) or name != name.strip() or any(ord(c) < 32 for c in name)
            or not isinstance(digest, str) or not _SHA.fullmatch(digest) or digest == "0" * 64
            for name, digest in weights.items()):
        bad.append("weight_sha256")
    output = doc.get("output_sha256")
    if not isinstance(output, str) or not _SHA.fullmatch(output) or output == "0" * 64 or (output_sha256 is not None and output != output_sha256):
        bad.append("output_sha256")
    revision = doc.get("revision")
    # Reject mutable Git refs and explicit absence/sentinel values. A version token
    # passing this syntax check still needs actual, hash-bound provenance review.
    if not _text(revision) or revision != revision.strip() or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._+:-]*", revision) \
            or revision.casefold() in ("head", "unknown", "unverified", "latest", "main", "master", "default", "none", "null", "na",
                "n/a", "n.a.", "not-applicable", "not_available", "resolved-at-run-time", "resolved_at_runtime") \
            or (isinstance(revision,str) and re.match(r"(?:head|latest|unknown|unverified|tbd|todo|current|stable)(?:$|[-_.:])", revision, re.I)) \
            or revision in ("0" * 40, "0" * 64):
        bad.append("revision")
    if "resolved_repository" in doc or "repo" in doc:
        repository = doc.get("resolved_repository",doc.get("repo"))
        if not _text(repository) or not isinstance(revision,str) or not re.fullmatch(r"[0-9a-f]{40}", revision):
            bad.append("revision")
    if not _text(doc.get("model")) or doc["model"].strip().casefold() in ("unknown", "unverified", "none", "null", "n/a"):
        bad.append("model")
    if type(doc.get("seed")) is not int or doc["seed"] < 0:
        bad.append("seed")
    if type(doc.get("steps")) is not int or doc["steps"] <= 0:
        bad.append("steps")
    if not _text(doc.get("prompt")):
        bad.append("prompt")
    return [f"{ident}: the generation record lacks valid {', '.join(sorted(set(bad)))}"] if bad else []


def _open_weight_provenance(reader, row, ident, authorization):
    """Only the reviewed open-weight alternative needs retained self-hosted run lineage.

    These are consistency checks on evidence, not authentication of a document's
    author or proof that a licence assertion is legally or scientifically true.
    """
    opens = []
    rec = row.get("generation_record")
    try:
        raw = reader.path(rec["path"]).read_bytes()
        doc = json.loads(raw) if hashlib.sha256(raw).hexdigest() == rec["sha256"] else None
    except (OSError,ValueError,RecursionError,TypeError,KeyError,AttributeError):
        doc = None
    if not isinstance(doc,dict):
        return [f"{ident}: reviewed basis lacks a bound generation record"]
    operator = doc.get("operator")
    if not _text(operator) or operator.strip().casefold() in ("unknown","unverified","none","null","n/a","tbd"):
        opens.append(f"{ident}: actual generation operator is not recorded")
    elif not isinstance(authorization,dict) or not _text(authorization.get("by")) or authorization["by"].strip().casefold() == operator.strip().casefold():
        opens.append(f"{ident}: commercial assessment must be independent of the actual generation operator")
    mode = "self_hosted_open_weights"
    if doc.get("execution_mode") != mode or not isinstance(authorization,dict) or authorization.get("execution_mode") != mode:
        opens.append(f"{ident}: reviewed basis requires evidenced self_hosted_open_weights execution")
    licence = row.get("licence_evidence")
    if row.get("licence") not in ("Apache-2.0","MIT","BSD-2-Clause","BSD-3-Clause","ISC") or not isinstance(licence,dict) or licence.get("spdx_id") != row.get("licence"):
        opens.append(f"{ident}: reviewed open-weight basis needs matching supported SPDX licence evidence")
    repository = doc.get("resolved_repository",doc.get("repo",doc.get("model")))
    revision = doc.get("revision")
    if not isinstance(repository,str) or not re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+",repository) \
            or not isinstance(revision,str) or not re.fullmatch(r"[0-9a-f]{40}",revision) or revision == "0"*40:
        opens.append(f"{ident}: reviewed basis needs the actual repository and immutable 40-hex revision")
    else:
        raw_url = licence.get("url") if isinstance(licence,dict) else None
        try:
            url = urlsplit(raw_url if isinstance(raw_url,str) else "")
        except ValueError:
            url = urlsplit("")
        prefixes = ("/"+repository+"/resolve/"+revision+"/", "/"+repository+"/blob/"+revision+"/")
        decoded_path = unquote(url.path)
        if url.scheme != "https" or url.netloc != "huggingface.co" or url.query or url.fragment \
                or any(part in (".","..") for part in decoded_path.split("/")) or "\\" in decoded_path or not any(
                url.path.startswith(prefix) and len(url.path)>len(prefix) for prefix in prefixes):
            opens.append(f"{ident}: licence body is not pinned to the same first-party HF repository/revision")
    ref = doc.get("run_manifest")
    missing = _bound_file(reader,ident,"the actual generation run manifest",ref)
    opens += missing
    manifest = None
    if not missing:
        try:
            raw = reader.path(ref["path"]).read_bytes()
            manifest = json.loads(raw) if hashlib.sha256(raw).hexdigest() == ref["sha256"] else None
        except (OSError,ValueError,RecursionError,TypeError,KeyError,AttributeError):
            pass
    if not isinstance(manifest,dict) or manifest.get("schema") != "earnalism.audiovisual-outputs.v1" or manifest.get("status") != "COMPLETE":
        opens.append(f"{ident}: actual run manifest is missing, changed or not COMPLETE")
    else:
        model = manifest.get("model")
        if not isinstance(model,dict) or model.get("repo") != repository or model.get("revision") != revision or model.get("weight_sha256") != doc.get("weight_sha256"):
            opens.append(f"{ident}: actual run model/revision/weight hashes differ from the generation record")
        output = doc.get("output_file")
        outputs = manifest.get("outputs")
        if not _text(output) or Path(output).is_absolute() or ".." in Path(output).parts or not isinstance(outputs,dict) or outputs.get(Path(output).name) != doc.get("output_sha256"):
            opens.append(f"{ident}: actual run manifest does not bind the named generated output digest")
    return opens


def _three_reviews(reader, row, ident, full=False, scope_sha=None):
    """The commercial authorization, third-party risk and exclusive-claims reviews of a model-made sound row (CR5-04): each
    must be a PASS whose cited evidence does not itself say HOLD, FAIL or NOT_SCANNED for this asset, and must bind the
    asset bytes and the licence page as read (`full`: and, on the reviewed-basis route, the rights scope). Whatever the route."""
    status, opens = "PASS", []
    licence = row.get("licence_evidence")
    reviews = row.get("rights_reviews") if isinstance(row.get("rights_reviews"), dict) else {}
    for name in ("commercial_authorization", "third_party_risk", "exclusive_claims"):
        review = reviews.get(name)
        result, missing = _decision(reader, review, ident + " " + name, "rights/assets.json",
                                    {"decision": name, "asset": ident, "asset_sha256": row.get("sha256")})
        status, opens = _worst([status, result]), opens + missing
        bound = isinstance(review, dict) and isinstance(licence, dict) and _SHA.fullmatch(str(row.get("sha256"))) is not None \
            and not any((review.get("asset_sha256") != row.get("sha256"), review.get("licence_sha256") != licence.get("sha256")))
        if full and (not bound or scope_sha is None or review.get("rights_scope_sha256") != scope_sha):
            bound = False
        if not bound:
            opens.append(f"{ident}: {name} does not bind the current asset/licence" + ("/scope" if full else ""))
    return _worst([status, "HOLD" if opens else "PASS"]), opens


def _reviewed_commercial_basis(reader, row, ident):
    """A bounded terms assessment is not an Apache grant over every output or an ownership claim.

    Reuse the existing independent rights decisions. The publication-contract helper
    additionally checks their bodies, reviewer independence, dates and distribution.
    """
    if row.get("commercial_use_basis") != OPEN_WEIGHT_BASIS:
        return "HOLD", [f"{ident}: no supported reviewed commercial-use basis, and no commercial_use_clause that contains the known "
                        f"grant passage of its SPDX licence id ({', '.join(GRANT_PASSAGES)})"]
    status, opens = "PASS", []
    licence = row.get("licence_evidence")
    scope = row.get("rights_scope")
    if not isinstance(licence, dict) or licence.get("full_text_verified") is not True or not all(
            _text(licence.get(k)) for k in ("url", "issuer", "fetched_at", "version")) or not _text(row.get("licence_read_at")):
        opens.append(f"{ident}: reviewed basis needs the actual primary licence/card body, source, version and read date")
    scope_sha = hashlib.sha256(json.dumps({k: v for k, v in scope.items() if k != "review"}, sort_keys=True,
        ensure_ascii=False, separators=(",", ":")).encode("utf-8")).hexdigest() if isinstance(scope, dict) else None
    if not isinstance(row.get("sha256"), str) or not _SHA.fullmatch(row["sha256"]):
        opens.append(f"{ident}: reviewed basis needs the actual output asset sha256")
    reviews = row.get("rights_reviews") if isinstance(row.get("rights_reviews"), dict) else {}
    result, missing = _three_reviews(reader, row, ident, True, scope_sha)
    status, opens = _worst([status, result]), opens + missing
    authorization = reviews.get("commercial_authorization")
    rec = row.get("generation_record")
    if not isinstance(authorization, dict) or authorization.get("basis") != OPEN_WEIGHT_BASIS or not isinstance(rec, dict) \
            or authorization.get("generation_record_sha256") != rec.get("sha256") or not isinstance(licence, dict) \
            or any(authorization.get("licence_" + k) != licence.get(k) for k in ("url", "issuer", "fetched_at", "version")):
        opens.append(f"{ident}: commercial assessment does not bind this basis, actual generation receipt and licence version")
    opens += _open_weight_provenance(reader,row,ident,authorization)
    exclusive = reviews.get("exclusive_claims")
    if row.get("exclusive_claim") is not False or not isinstance(exclusive, dict) or exclusive.get("result") != "not_claimed":
        opens.append(f"{ident}: reviewed open-weight use must not assert exclusive output rights")
    return _worst([status, "HOLD" if opens else "PASS"]), opens


def _squash(text):
    # Whitespace runs, including non-breaking spaces, are one space: root accepts that equivalence for a quotation.
    return re.sub(r"\s+", " ", text).strip()


def clause_sha256(clause):
    """What commercial_authorization must carry: the sha256 of the clause as normalised above."""
    return hashlib.sha256(_squash(clause).encode("utf-8")).hexdigest()


CLAUSE_MIN_WORDS = 8
# CR7-07: the clause route accepts only a clause that CONTAINS the grant passage of the row's SPDX licence id, quoted from
# that licence's own text (kept short, compared after the whitespace squash and case-folded). A licence id with no entry here
# goes to the reviewed-basis route. The table starts with the licence the Earth title's model rows actually name.
GRANT_PASSAGES = {
    "Apache-2.0": "hereby grants to You a perpetual, worldwide, non-exclusive, no-charge, royalty-free, irrevocable copyright "
                  "license to reproduce, prepare Derivative Works of, publicly display, publicly perform, sublicense, and "
                  "distribute the Work",
    "MIT": "Permission is hereby granted, free of charge, to any person obtaining a copy of this software and associated "
           "documentation files (the \"Software\"), to deal in the Software without restriction",
}


RESTRICTING = re.compile(
    r"non[\s\-_]*commercial|not\s+for\s+commercial|no\s+commercial|without\s+commercial|"
    r"(?:research|evaluation|academic|educational|personal)\s+(?:\w+\s+){0,2}only|for\s+research\s+purposes",
    re.IGNORECASE)


OTHER_RESTRICTION = re.compile(
    r"commerc|prohibit|forbid|may\s+not|must\s+not|shall\s+not\s+be\s+used|not\s+be\s+used|not\s+(?:permitted|allowed|licen[sc]ed)|"
    r"editorial|resale|resell|(?<![a-z0-9])nc(?![a-z0-9])|by[\s\-_]*nc|restrict", re.IGNORECASE)


# CR10-06: the canonical Apache License, Version 2.0 text (the Apache Software Foundation's LICENSE-2.0, as the standard
# LICENSE file carries it) is bound by hash, not by words. Each entry is (length, sha256) of the text after `publication_
# contract.flat` (NFKC, format characters dropped, white space one space): the full file with its appendix, and the terms
# alone (to END OF TERMS AND CONDITIONS). Its own clauses ("may not", "commercial", "Trademarks") would trip the restriction
# words on every genuine Apache page, so the canonical text is taken out of a page and only the rest is searched. A page that
# merely resembles it is not taken out: the hash of the window must equal.
APACHE_2_0 = ((10221, "0ffddef9e48f8a09aed5caf2d44f7ba1c1be2d9b8e0a6f693b1635b2d5566645"),
              (9129, "59d8f0ba87ad9a2f1a431123c8d16646e5b89ba53653e818f16d136d77263c99"))
APACHE_2_0_START = "Apache License Version 2.0, January 2004"


def _outside_canonical(text):
    """`text` (already `flat`) with every window that is the canonical Apache-2.0 text taken out."""
    for length, digest in APACHE_2_0:
        start = text.find(APACHE_2_0_START)
        while start != -1:
            window = text[start:start + length]
            if len(window) == length and hashlib.sha256(window.encode("utf-8")).hexdigest() == digest:
                text = text[:start] + " " + text[start + length:]
                start = text.find(APACHE_2_0_START, start)
            else:
                start = text.find(APACHE_2_0_START, start + 1)
    return text


def _page_variants(raw):
    """CR10-04: what a person reading a licence page sees, however the markup is split: the text as it is, with tags removed
    (both without and with a space where a tag was), character references resolved, format characters (soft hyphens) dropped
    and white space collapsed."""
    from . import publication_contract
    flat = publication_contract.flat
    seen = []
    for text in (raw, re.sub(r"<[^>]*>", "", raw), re.sub(r"<[^>]*>", " ", raw)):
        for v in (flat(html.unescape(text)), flat(text)):
            if v not in seen:
                seen.append(v)
    return seen


def _other_sentences_restrict(text, clause):
    """CR9-06: with the quoted clause taken out, does any other part of the page speak of commercial use, prohibition,
    editorial-only use, a non-commercial licence or a restriction? (A false HOLD on honest text is the accepted cost.)"""
    from . import publication_contract
    rest = publication_contract.flat(text)
    if _text(clause):
        rest = rest.replace(publication_contract.flat(clause), " ")
    return OTHER_RESTRICTION.search(rest) is not None


def _page_restricts(raw, clause=None):
    """(restricting, other) for one page: after the normalisations of `_page_variants`, the canonical Apache text taken out and
    the quoted clause (if any) taken out, the restricting words, and the other restriction words."""
    from . import publication_contract
    clause = publication_contract.flat(clause) if _text(clause) else None
    restricting = other = False
    for v in _page_variants(raw):
        rest = _outside_canonical(v)
        if RESTRICTING.search(rest):
            restricting = True
        if OTHER_RESTRICTION.search(rest.replace(clause, " ") if clause else rest):
            other = True
    return restricting, other


def _clause_at_sentence_end(raw, clause):
    """CR10-04 (r6): the quoted clause must end where a sentence of the page ends: its own last character is . ! or ?, or the
    next character on the page is one of those, or the page ends there."""
    from . import publication_contract
    c = publication_contract.flat(clause)
    for v in _page_variants(raw):
        at = v.find(c)
        while at != -1:
            end = at + len(c)
            if c[-1:] in ".!?" or not v[end:].strip() or v[end:].lstrip()[:1] in ".!?":
                return True
            at = v.find(c, at + 1)
    return False


def _grants_commercial_use(row):
    """True when the row's clause contains the known grant passage of its SPDX licence id."""
    licence, clause = row.get("licence_evidence"), row.get("commercial_use_clause")
    passage = GRANT_PASSAGES.get(licence.get("spdx_id")) if isinstance(licence, dict) and licence.get("spdx_id") == row.get("licence") else None
    return bool(passage and _text(clause) and _squash(passage).casefold() in _squash(clause).casefold())


def _cited_pages(reader, row):
    """The text files a row's rights reviews cite, one level into the registered review records they cite: what a person has
    to read to know what the licence and the model card say. A registered record itself is not a page."""
    from . import publication_contract
    reviews = row.get("rights_reviews") if isinstance(row.get("rights_reviews"), dict) else {}
    paths, queue = [], []
    for review in reviews.values():
        for ref in (review.get("evidence") if isinstance(review, dict) and isinstance(review.get("evidence"), list) else []):
            queue.append(ref)
    def registered(rel):
        try:
            doc = json.loads(reader.path(rel).read_bytes())
        except (OSError, ValueError, RecursionError, AttributeError):
            return None
        return doc if isinstance(doc, dict) and doc.get("schema") in publication_contract.KNOWN_EVIDENCE else None

    def bound(ref):
        path = ref.get("path") if isinstance(ref, dict) else None
        return path if isinstance(path, str) and reader.note(path) and reader.seen.get(path) == ref.get("sha256") else None

    for ref in queue:
        path = bound(ref)
        if path is None:
            continue
        doc = registered(path)
        if doc is None:
            paths.append(path)
            continue
        for inner in doc.get("evidence") if isinstance(doc.get("evidence"), list) else []:
            ipath = bound(inner)
            if ipath is not None and registered(ipath) is None:
                paths.append(ipath)
    return list(dict.fromkeys(paths))


def _clause_problems(reader, row, ident):
    """CR5-04, CR6-06, CR10-04: an explicit commercial_use_clause is a verbatim passage of at least CLAUSE_MIN_WORDS words of
    the hash-bound licence evidence text (matched at word boundaries, after markup, character references and format
    characters are normalised), it ends at a sentence end of the page, no restricting words stand on that page or on any other
    text file the row's reviews cite (outside the canonical Apache-2.0 text, CR10-06), and the commercial-authorisation review
    attests that exact passage by carrying its hash."""
    from . import publication_contract
    clause, licence = row.get("commercial_use_clause"), row.get("licence_evidence")
    path = licence.get("path") if isinstance(licence, dict) else None
    p = reader.path(path) if isinstance(path, str) else None
    try:
        body = p.read_bytes() if p is not None else None
        text = body.decode("utf-8") if body is not None and hashlib.sha256(body).hexdigest() == licence.get("sha256") else None
    except (OSError, UnicodeDecodeError):
        text = None
    if text is None:
        return [f"{ident}: the licence text the commercial_use_clause must be quoted from cannot be read as bound"]
    cited = _cited_pages(reader, row)
    reader.clause_files[ident] = sorted({path} | set(cited))
    opens = []
    squashed = publication_contract.flat(clause) if _text(clause) else ""
    if not _text(clause) or len(re.findall(r"[^\W\d_]+", clause)) < CLAUSE_MIN_WORDS:
        opens.append(f"{ident}: the commercial_use_clause has fewer than {CLAUSE_MIN_WORDS} alphabetic words")
    elif not any(re.search(r"(?<!\w)" + re.escape(squashed) + r"(?!\w)", v) for v in _page_variants(text)):
        opens.append(f"{ident}: the commercial_use_clause is not a verbatim passage of the hash-bound licence evidence")
    elif not _clause_at_sentence_end(text, clause):
        opens.append(f"{ident}: the commercial_use_clause stops inside a sentence of the licence page, which may go on to take "
                     "the grant back; quote the whole sentence")
    else:
        restricting, other = _page_restricts(text, clause)
        if restricting:          # CR8-08: the page, not only the clause, may not take the grant back
            opens.append(f"{ident}: the licence page also contains restricting words (non-commercial, research only, evaluation "
                         "only, no commercial use, personal use only), so a clause quoted from it is not a grant of commercial use")
        elif other:
            opens.append(f"{ident}: another sentence of the licence page speaks of commercial use, a prohibition, editorial-only use "
                         "or a non-commercial licence, so a clause quoted from it is not a grant of commercial use")
    for rel in cited:                      # CR10-04 (r1): every other text file the reviews cite is searched as well
        if rel == path:
            continue
        other_text = publication_contract._plain_text(reader, rel)
        if other_text is not None and any(_page_restricts(other_text)):
            opens.append(f"{ident}: {rel}, which a rights review cites, contains restricting words or speaks of commercial use, "
                         "a prohibition or a non-commercial licence")
    reviews = row.get("rights_reviews") if isinstance(row.get("rights_reviews"), dict) else {}
    authorization = reviews.get("commercial_authorization")
    if _text(clause) and (not isinstance(authorization, dict) or authorization.get("clause_sha256") != clause_sha256(clause)):
        opens.append(f"{ident}: commercial_authorization does not carry the sha256 of the commercial_use_clause")
    return opens


def _bound_evidence(reader, ident, what, refs, subject):
    """Open items unless `refs` is a non-empty list of hash-bound files, one of them a registered review record that says
    PASS for `subject` (rules 7)."""
    if not isinstance(refs, list) or not refs:
        return [f"{ident}: {what} names no evidence file"]
    opens = []
    for ref in refs:
        opens += _bound_file(reader, ident, f"{what} evidence", ref)
    if opens:
        return opens
    from . import publication_contract
    refusals, _ = publication_contract.evidence_refusals(reader, refs, subject)
    return [f"{ident}: {what} refused, {why}" for why in refusals]


def _content_id_problems(reader, row, ident):
    """(a match was recorded, open items). `content_id` is one entry or a list of entries; every platform in PLATFORMS needs
    its own `platform_checks` entry on the exact master (with the upload identity), backed by a registered record bound to
    that master and upload, or a `not_applicable` entry with a reason code (NOT_APPLICABLE_REASONS): `not_a_destination` is
    checked against the publication contract's destinations (CR7-09), `platform_has_no_matching_system` needs a registered
    record for that platform fact. An offline corpus scan is a risk note and never a `no_match` for the gate."""
    from . import publication_contract
    cid = row.get("content_id")
    entries = [cid] if isinstance(cid, dict) else cid if isinstance(cid, list) and cid else None
    if entries is None or not all(isinstance(e, dict) for e in entries):
        return False, [f"{ident}: no Content ID check is recorded (checked, method, result, at)"]
    opens, covered, matched = [], set(), False
    subject = {"decision": "content_id", "asset": ident, "asset_sha256": row.get("sha256"), "master_sha256": reader.film_sha}
    for e in entries:
        if e.get("method") == "not_applicable":
            if e.get("platform") not in PLATFORMS or e.get("reason") not in NOT_APPLICABLE_REASONS \
                    or publication_contract._review_time(e.get("at")) is None:
                opens.append(f"{ident}: a not_applicable Content ID entry needs a platform, a reason code "
                             f"({', '.join(NOT_APPLICABLE_REASONS)}) and a date")
                continue
            if e["reason"] == "not_a_destination":
                reader.cid_not_destination.add((ident, e["platform"]))
                covered.add(e["platform"])
                continue
            bad = _bound_evidence(reader, ident, "the Content ID not-applicable record", e.get("evidence"),
                                  dict(subject, decision="content_id_not_applicable", platform=e["platform"]))
            opens += bad
            if not bad:
                covered.add(e["platform"])
            continue
        if e.get("checked") is not True or not _text(e.get("method")) or publication_contract._review_time(e.get("at")) is None \
                or e.get("result") not in CONTENT_ID_RESULTS:
            opens.append(f"{ident}: no Content ID check is recorded (checked, method, result, at)")
            continue
        if e["result"] == "match":
            matched = True
            continue
        if e["method"] == "platform_checks":
            problems = []
            if e.get("platform") not in PLATFORMS or not _text(e.get("upload_identity")):
                problems.append(f"{ident}: platform_checks needs the platform and the upload identity it was run on")
            if reader.film_sha is None or e.get("master_sha256") != reader.film_sha:
                problems.append(f"{ident}: platform_checks is not bound to the exact master sha256 of this decision")
            problems += _bound_evidence(reader, ident, "the platform Content ID check", e.get("evidence"),
                                        dict(subject, platform=e.get("platform"), upload_identity=e.get("upload_identity")))
            if e["result"] == "inconclusive":
                problems.append(f"{ident}: the Content ID check was inconclusive")
            opens += problems
            if not problems:
                covered.add(e["platform"])
        elif e["method"] == "limited_corpus_scan":
            if not all(_text(e.get(k)) for k in ("tool", "version", "corpus")):
                opens.append(f"{ident}: a limited corpus scan needs its tool, version and corpus")
            opens.append(f"{ident}: a limited corpus scan is a risk note, not a platform Content ID result; platform_checks "
                         "on the exact master is needed")
        else:
            opens.append(f"{ident}: the Content ID method must be one of {', '.join(CONTENT_ID_METHODS)} or not_applicable")
    if not matched:
        opens += [f"{ident}: no platform Content ID check, or evidenced not-applicable entry, for {p}"
                  for p in PLATFORMS if p not in covered]
    identities = [e.get("upload_identity") for e in entries if e.get("method") == "platform_checks" and e.get("platform") in PLATFORMS]
    if len(identities) != len(set(map(str, identities))):          # CR8-13: one upload identity cannot stand for two platforms
        opens.append(f"{ident}: two platforms' Content ID checks name the same upload identity")
    return matched, opens


def _monetisation_problems(reader, row, ident):
    """Each platform's note is one of a closed set; `eligible_assessed` needs, per platform, hash-bound evidence of which
    one record is a registered review (or music) record that says eligible_assessed / PASS for that platform and asset."""
    mon = row.get("monetisation")
    if not isinstance(mon, dict):
        return [f"{ident}: no monetisation note for each of {', '.join(PLATFORMS)}"]
    opens = [f"{ident}: monetisation for {p} must be one of {', '.join(MONETISATION_VALUES)}"
             for p in PLATFORMS if mon.get(p) not in MONETISATION_VALUES]
    for p in PLATFORMS:
        if mon.get(p) == "eligible_assessed":
            ev = mon.get("evidence")
            opens += _bound_evidence(reader, ident, f"the {p} monetisation assessment", ev.get(p) if isinstance(ev, dict) else ev,
                                     {"decision": "monetisation", "platform": p, "asset": ident,
                                      "asset_sha256": row.get("sha256"), "platforms": [p]})
    return opens


def _origin_problems(reader, row, ident):
    """(status, open items) of a row's origin and ownership claim. FAIL: a record that says model output is human-made or
    exclusively owned. HOLD: anything required and missing. Never PASS on a licence label alone."""
    kind, ai = row.get("kind"), row.get("ai_generated")
    origin, claim = row.get("origin"), row.get("ownership_claim")
    required = kind in SOUND_KINDS or ai is True
    if not required and origin is None and claim is None:
        return "PASS", []
    status, opens = "PASS", []

    def hold(msg):
        nonlocal status
        status = _worst([status, "HOLD"])
        opens.append(f"{ident}: {msg}")

    def fail(msg):
        nonlocal status
        status = "FAIL"
        opens.append(f"{ident}: {msg}")

    for name, value, allowed in (("origin", origin, ORIGINS), ("ownership_claim", claim, OWNERSHIP_CLAIMS)):
        if value is None:
            if required:
                hold(f"{name} is not stated")
        elif value not in allowed:
            hold(f"{name} {value!r} is not one of {', '.join(allowed)}")
    if ai is True and origin == "human_authored":
        fail("model output is recorded as human-authored")
    if ai is True and claim == "exclusive_owned":
        fail("model output is recorded as exclusively owned")
    if origin in MODEL_MADE and ai is False:
        fail(f"origin is {origin} but ai_generated is false")
    if ai is True and origin == "script_synthesised":
        fail("a model's output is recorded as made by deterministic code")
    if ai is True and origin == "public_domain":
        hold("model output is not accepted as public domain without evidence of its own")
    words = row.get("owner_words")
    if claim == "dedicated_cc0" and origin in ("script_synthesised", "human_authored") + MODEL_MADE \
            and not (isinstance(words, dict) and _text(words.get("quote")) and _text(words.get("at"))):
        hold("a CC0 dedication by Earnalism itself is the owner's decision: it needs the owner's own words (owner_words: "
             "quote and at); a third party's dedication, with its evidence, is not affected")
    if claim == "exclusive_owned":
        missing = _bound_file(reader, ident, "the ownership evidence", row.get("ownership_evidence"))
        if missing:
            status, opens = _worst([status, "HOLD"]), opens + missing
    if ai is True and kind not in SOUND_KINDS and status != "FAIL":      # CR7-08: an AI-made voice or picture is reviewed too
        review_status, review_opens = _three_reviews(reader, row, ident)
        status, opens = _worst([status, review_status]), opens + review_opens
    if kind not in SOUND_KINDS or status == "FAIL" or origin not in MODEL_MADE + ("script_synthesised",):
        return status, opens
    if origin == "script_synthesised":
        more = _bound_file(reader, ident, "the generating script", row.get("generating_script"))
        if not more:
            script = row["generating_script"]
            try:
                raw = reader.path(script["path"]).read_bytes()
                if hashlib.sha256(raw).hexdigest() != script["sha256"] or not raw.strip():
                    more.append(f"{ident}: the generating script is empty or changed since review")
            except OSError:
                more.append(f"{ident}: the generating script is unreadable")
        if claim not in ("dedicated_cc0", "owner_authorised_use"):
            more.append(f"{ident}: a script-made sound needs ownership_claim dedicated_cc0 or owner_authorised_use")
        words = row.get("owner_words")
        if not isinstance(words, dict) or not _text(words.get("quote")) or not _text(words.get("at")) \
                or not reader.note(str(words.get("record") or "")):
            more.append(f"{ident}: the owner's words (quote, date, record on file) are not cited")
        return _worst([status, "HOLD" if more else "PASS"]), opens + more
    more = []         # a model-made sound; the licence as read and the licence itself are checked for every row above
    rec = row.get("generation_record")
    more += _bound_file(reader, ident, "the generation record", rec)
    if not more:
        more += _generation_problems(reader, ident, rec, row.get("sha256"))
    clause_route = row.get("commercial_use_basis") is None and _grants_commercial_use(row)
    if row.get("commercial_use") == "yes" and not clause_route:
        basis_status, basis_opens = _reviewed_commercial_basis(reader, row, ident)
        status, more = _worst([status, basis_status]), more + basis_opens
    else:
        # CR5-04: the explicit clause is not a way round the three rights reviews, and it must be in the licence text
        if row.get("commercial_use") == "yes":
            more += _clause_problems(reader, row, ident)
        review_status, review_opens = _three_reviews(reader, row, ident)
        status, more = _worst([status, review_status]), more + review_opens
    matched, cid_opens = _content_id_problems(reader, row, ident)
    if matched:
        status = "FAIL"
        opens.append(f"{ident}: the Content ID check recorded a match")
    more += cid_opens + _monetisation_problems(reader, row, ident)
    if row.get("attribution") is None and not _text(row.get("attribution_reason")):
        more.append(f"{ident}: attribution is null without a reason (attribution_reason)")
    if not _text(row.get("restrictions")):
        more.append(f"{ident}: redistribution and synchronisation limits are not recorded (restrictions)")
    return _worst([status, "HOLD" if more else "PASS"]), opens + more


def _narration_sha(script_sha, takes):
    """The subject hash of a narration review: the script's hash and the sorted hashes of the selected takes."""
    shas = sorted(str(t.get("sha256")) for t in takes if isinstance(t, dict)) if isinstance(takes, list) else []
    return hashlib.sha256(json.dumps({"script": script_sha, "takes": shas}, sort_keys=True,
                                     separators=(",", ":")).encode("utf-8")).hexdigest()


def _prove_gate(reader, root, film_sha):
    from . import prove
    evidence = []
    folder = root / "prove"
    try:
        in_force = f"contract-v{prove.governing(root)['version']}.json"
    except Exception:                              # noqa: BLE001 - unknown: every version is treated as relied on
        in_force = None
    reader.in_force = None if in_force is None else "prove/" + in_force
    for p in sorted(folder.glob("contract-v*.json")) + [folder / n for n in (
            "versions.json", "tests.jsonl", "gates.jsonl", "scores.jsonl", "defects.jsonl")]:
        rel = p.relative_to(root).as_posix()
        superseded = in_force is not None and p.name.startswith("contract-v") and p.name != in_force
        with reader.for_gates(*(() if superseded else ("prove.verdict",))):
            if reader.note(rel):
                evidence.append(rel)
    try:
        entries = [e for e in prove.versions(root) if e.get("film_sha256") == film_sha]
        if not entries:
            return _gate("prove.verdict", "HOLD", evidence, ["this exact master is not a registered film version"])
        v = prove.verdict(root, entries[-1]["version"])
    except (prove.Refused, OSError, ValueError, KeyError, TypeError) as e:
        return _gate("prove.verdict", "HOLD", evidence, [f"no acceptance verdict can be computed ({type(e).__name__})"])
    word = v.get("verdict")
    if word == "ACCEPTED":
        return _gate("prove.verdict", "PASS", evidence, [])
    reasons = [str(r) for r in (v.get("reasons") or [])][:12] or [f"the contract's verdict is {word}"]
    return _gate("prove.verdict", "FAIL" if word == "REJECTED" else "HOLD", evidence, reasons)


WORDING_READ = "rights/wording-read.json"
WORDING_READ_SCHEMA = "eav.wording-read/1"
WORDING_READ_KEYS = ("schema", "title_id", "list_sha256", "opened", "reader", "reader_role", "producer", "read_at", "verdict")
WORDING_READ_VERDICT = "no unresolved condition found"
READER_ROLES = ("owner", "independent-reviewer", "rights-reviewer", "legal-counsel")     # closed: never a producer role
NOT_READ = "wording not read by a person or independent reviewer"
# the gate's own judgement ledgers, read whole; any other log is relied on only as an excerpt file a record cites by hash
_OWN_LEDGERS = ("prove/tests.jsonl", "prove/gates.jsonl", "prove/scores.jsonl", "prove/defects.jsonl",
                "rights/publication-events.jsonl")
_LIVE_NAMES = ("heartbeat.json", "checkpoint.json", "task_ledger.json", "live_status.md")
_OLD_CLEARANCE = re.compile(r"(?:^|/)(?:script-clearance-v\d[^/]*|[^/]*superseded[^/]*)$", re.IGNORECASE)
_CONTRACT_FILE = re.compile(r"(?:^|/)prove/contract-v\d+\.json$")
_AV = (".mp4", ".mov", ".mkv", ".webm", ".m4a", ".mp3", ".wav", ".flac", ".ogg", ".aac")
_TEXTUAL = (".txt", ".md", ".html", ".htm", ".json", ".jsonl", ".csv", ".tsv", ".srt", ".vtt", ".xml", ".yaml", ".yml", ".py")
_MAGIC = (b"%PDF", b"\x89PNG\r\n\x1a\n", b"\xff\xd8\xff", b"GIF87a", b"GIF89a", b"PK\x03\x04", b"ID3", b"\xff\xfb",
          b"\xff\xf3", b"\xff\xf2", b"fLaC", b"OggS", b"\x1aE\xdf\xa3", b"RIFF", b"II*\x00", b"MM\x00*",
          b"\x00\x01\x00\x00", b"OTTO", b"wOFF", b"wOF2", b"\x1f\x8b")


def _strings(node, pointer=""):
    """What a parsed document says, with JSON pointers: every string; every other value as "key: value"; a wordy key over a
    list or an object by itself."""
    stack = [(node, pointer, "")]
    while stack:
        cur, at, name = stack.pop()
        if isinstance(cur, str):
            yield at, cur
        elif isinstance(cur, dict):
            for key, value in reversed(list(cur.items())):
                where = at + "/" + str(key).replace("~", "~0").replace("/", "~1")
                if isinstance(value, (dict, list)) and (not value or len(re.findall(r"[A-Za-z]+", str(key))) >= 3):
                    yield where, str(key)
                stack.append((value, where, str(key)))
        elif isinstance(cur, list):
            stack.extend((value, f"{at}/{i}", name) for i, value in reversed(list(enumerate(cur))))
        else:
            yield at, f"{name}: {json.dumps(cur)}"


def _free_text(value):
    """Everything but what cannot carry wording: a bare sha256 and a date or date-time (both are still bound by file hash)."""
    from .publication_contract import read_time
    return _SHA.fullmatch(value) is None and not (value[:4].isdigit() and read_time(value) is not None)


EXCERPT_SCHEMA = "eav.excerpt/1"
EXCERPT_KEYS = ("schema", "source", "source_sha256", "first_line", "last_line", "text")


def _is_log(name):
    return name.endswith(".jsonl") or name.rsplit("/", 1)[-1] in _LIVE_NAMES


def _excerpt(reader, rel, doc):
    """RC14-10: an excerpt is relied on only as {schema, source, source_sha256, first_line, last_line, text} whose text is,
    byte for byte, those lines of that source. source_sha256 is the source file's; for a live log it may be that of its
    bytes up to last_line, so that later entries do not void it. (entries, False, None) or ([], False, why not)."""
    no = [], False, (f"{rel} is not a bound excerpt ({EXCERPT_SCHEMA}: {', '.join(EXCERPT_KEYS)}) whose text is exactly those "
                     "lines of a source with that sha256")
    if not isinstance(doc, dict) or set(doc) != set(EXCERPT_KEYS) or doc["schema"] != EXCERPT_SCHEMA:
        return no
    source, first, last, text = doc["source"], doc["first_line"], doc["last_line"], doc["text"]
    if not (isinstance(source, str) and isinstance(text, str) and type(first) is int and type(last) is int) or source == rel:
        return no
    path = reader.path(source)
    if path is None:
        return no
    raw = path.read_bytes()
    lines = raw.splitlines(keepends=True)
    if not 1 <= first <= last <= len(lines) or text.encode("utf-8", "surrogatepass") != b"".join(lines[first - 1:last]):
        return no
    whole = hashlib.sha256(raw).hexdigest()
    log = _is_log(source.lower())
    if doc["source_sha256"] != whole and not (log and doc["source_sha256"] == hashlib.sha256(b"".join(lines[:last])).hexdigest()):
        return no
    where = f"excerpt of {source}, lines {first} to {last}" + ("" if log else f" of {len(lines)}")
    return [("/source", where), ("/text", text)], False, None


def _said(reader, rel):
    """What one relied-on file gives the reader: ([(pointer, text)], needs opening, why it cannot be relied on or None)."""
    from .publication_contract import MAX_EVIDENCE_BYTES, _strict_json
    path, name, cited = reader.path(rel), rel.lower(), rel in reader.cited
    own = rel in _OWN_LEDGERS
    if "excerpts" in rel.split("/")[:-1]:
        try:
            doc = _strict_json(path.read_bytes().decode("utf-8-sig")) if path.stat().st_size <= MAX_EVIDENCE_BYTES else None
        except (ValueError, RecursionError):
            doc = None
        return _excerpt(reader, rel, doc)
    if not own and _is_log(name):
        return [], False, (f"{rel} is a live log and cannot be relied on whole; cite the lines needed as a bound excerpt "
                           f"({EXCERPT_SCHEMA} under an excerpts/ folder)")
    if _OLD_CLEARANCE.search(rel) or (_CONTRACT_FILE.search(rel) and reader.in_force not in (None, rel)):
        return [], False, (f"{rel} is a superseded record and cannot be relied on whole; cite the lines needed as a bound "
                           f"excerpt ({EXCERPT_SCHEMA} under an excerpts/ folder)")
    size, textual = path.stat().st_size, name.endswith(_TEXTUAL)
    if not textual and not cited and (name.endswith(_AV) or size > MAX_EVIDENCE_BYTES):
        return [], False, None                                  # the work's own bytes, bound by the file hash
    if size > MAX_EVIDENCE_BYTES and not own:
        if textual:
            return [], False, f"{rel} is too large to be read; cite an excerpt"
        head = path.read_bytes()[:16]
        binary = head.startswith(_MAGIC) or head[4:8] == b"ftyp"
        return [], binary, None if binary else f"{rel} is too large to be read; cite an excerpt"
    raw = path.read_bytes()
    try:
        text = raw.decode("utf-8-sig")
        text = None if "\x00" in text else text
    except UnicodeDecodeError:
        text = None
    if text is None:
        if raw.startswith(_MAGIC) or raw[4:8] == b"ftyp":
            return [], cited, None
        if cited or textual:
            return [], False, f"{rel} is not UTF-8 text nor a recognised binary format, so its wording cannot be read"
        return [], False, None
    # RC14-12: bytes of a binary format have to be opened even when they happen to decode; the text is listed as well
    binary = cited and (name.endswith(".pdf") or raw.startswith(_MAGIC) or raw[4:8] == b"ftyp")
    if not name.endswith((".json", ".jsonl")):
        return [("", text)] if text.strip() else [], binary, None
    try:
        if name.endswith(".jsonl"):
            docs = [(f"/{i}", _strict_json(line)) for i, line in enumerate(text.splitlines()) if line.strip()]
        else:
            docs = [("", _strict_json(text))]
    except (ValueError, RecursionError):
        return [], False, f"{rel} is not strict JSON (a repeated key or a malformed value), so it could hide wording"
    if any(isinstance(doc, dict) and doc.get("schema") == EXCERPT_SCHEMA for _base, doc in docs):
        return _excerpt(reader, rel, docs[0][1] if len(docs) == 1 else None)
    return [(at, v) for base, doc in docs for at, v in _strings(doc, base) if _free_text(v)], binary, None


def _wording_list(reader, gates):
    """Rules 14: the wording the PASS gates rest on. Holds (in `gates`) every PASS gate that relies on a file whose wording
    cannot be read, then lists, for the gates still at PASS, each distinct string once with its places, the text of cited
    prose, one line for each cited binary file, and the sha256 of every file relied on. A gate that is not at PASS relies on
    nothing, so nothing of it is listed. The publication policy's words and the read record are not the title's wording."""
    said = {}
    for g in gates:
        if g["status"] != "PASS":
            continue
        for rel in sorted(reader.seen):
            if rel in (REPO + POLICY, WORDING_READ) or g["id"] not in reader.used.get(rel, ()):
                continue
            if rel not in said:
                said[rel] = _said(reader, rel)
            if said[rel][2]:
                g["status"], g["open"] = "HOLD", g["open"] + [said[rel][2]]
    passing = {g["id"] for g in gates if g["status"] == "PASS"}
    files, places, opened, per_gate = {}, {}, set(), {g: set() for g in passing}
    newest = None
    for rel in sorted(reader.seen):
        mine = passing & reader.used.get(rel, set())
        if not mine or rel == WORDING_READ:
            continue
        files[rel] = reader.seen[rel]
        if rel == REPO + POLICY:
            continue
        strings, binary, _ = said[rel]
        dated = _newest_time(reader, rel)
        newest = dated if newest is None or (dated is not None and dated > newest) else newest
        if binary:
            opened.add(reader.seen[rel])
            strings = [("", "not text: open it; sha256 " + reader.seen[rel])] + strings
        for at, value in strings:
            value = value.encode("utf-8", "backslashreplace").decode("utf-8")
            places.setdefault(value, []).append(rel + ("#" + at if at else ""))
            for gid in mine:
                per_gate[gid].add(value)
    entries = [{"text": text, "at": sorted(places[text])} for text in sorted(places)]
    raw = json.dumps({"entries": entries, "files": files}, sort_keys=True, ensure_ascii=True, separators=(",", ":"))
    return {"sha256": hashlib.sha256(raw.encode("ascii")).hexdigest() if files else None, "count": len(entries),
            "gates": {g: len(per_gate[g]) for g in GATES if g in per_gate}, "opened_required": sorted(opened),
            "files": files, "entries": entries, "newest_record_at": newest.isoformat() if newest else None}


def _newest_time(reader, rel):
    """The newest reviewed_at a relied-on JSON file carries; None when it has none. Review times only: the gate refuses one
    later than its clock, so the answer does not move with the clock, and the other "at" fields may lie ahead of a read."""
    from . import publication_contract as pc
    path = reader.path(rel)
    if not rel.lower().endswith((".json", ".jsonl")) or path.stat().st_size > pc.MAX_EVIDENCE_BYTES:
        return None
    try:
        text = path.read_bytes().decode("utf-8-sig")
        stack = [json.loads(x) for x in (text.splitlines() if rel.lower().endswith(".jsonl") else [text]) if x.strip()]
    except (ValueError, RecursionError):
        return None
    newest = None
    while stack:
        cur = stack.pop()
        if isinstance(cur, list):
            stack.extend(cur)
        elif isinstance(cur, dict):
            at = pc._review_time(cur.get("reviewed_at"))
            if at is not None and (newest is None or at > newest):
                newest = at
            stack.extend(v for v in cur.values() if isinstance(v, (dict, list)))
    return newest


def _reader_is_producer(reader_id, producer_id):
    """RC14-11: the same identity under the spellings the gate can know: case, separators, look-alike letters and digits,
    one inside the other, the same words in another order, or a name that says producer or root."""
    from .publication_contract import _CONFUSABLE_CASED
    def words(value):
        value = value.translate(_CONFUSABLE_CASED).casefold()
        return [value.translate(str.maketrans({"0": "o", "1": one, "3": "e", "5": "s"})) for one in ("l", "i")]
    for mine, theirs in zip(words(reader_id), words(producer_id)):
        a, b = re.sub(r"[\W_]", "", mine), re.sub(r"[\W_]", "", theirs)
        parts = re.split(r"[\W_]+", mine)
        if not a or a in b or b in a or "producer" in a or "root" in parts or \
                sorted(filter(None, parts)) == sorted(filter(None, re.split(r"[\W_]+", theirs))):
            return True
    return False


def _wording_read_problem(reader, listing):
    """None when rights/wording-read.json says a person or independent reviewer read exactly this list, opened every file in
    it that is not text and found no unresolved condition; otherwise why not."""
    from . import publication_contract as pc
    doc, why = reader.json(WORDING_READ, WORDING_READ_SCHEMA)
    if doc is None:
        return why
    if set(doc) != set(WORDING_READ_KEYS):
        return f"{WORDING_READ} must have exactly the keys {', '.join(WORDING_READ_KEYS)}"
    if not _text(reader.title_id) or doc["title_id"] != reader.title_id:
        return "the record is for another title"
    if doc["list_sha256"] != listing["sha256"]:
        return "the record names another wording list (the wording changed since it was read)"
    opened = doc["opened"]
    if not isinstance(opened, list) or not all(isinstance(x, str) for x in opened) \
            or sorted(set(opened)) != listing["opened_required"]:
        return "opened must name exactly the sha256 of every listed file that is not text"
    if not all(isinstance(doc[k], str) and pc._ROLE.match(doc[k]) for k in ("reader", "reader_role", "producer")):
        return "reader, reader_role and producer must be role identifiers (letters, digits, . _ : -), not names"
    if _reader_is_producer(doc["reader"], doc["producer"]):
        return "reader and producer are the same"
    if doc["reader_role"] not in READER_ROLES:
        return f"reader_role must be one of {', '.join(READER_ROLES)}"
    if not _text(reader.producer) or doc["producer"] != reader.producer:
        return "the record does not name the producer the title declares"
    at = pc._review_time(doc["read_at"])
    if at is None or at < pc.MIN_REVIEW_DATE or at > reader.now + pc.REVIEW_SKEW:
        return "read_at is missing, has no zone, is before 2026-01-01 or is later than the decision clock"
    if listing["newest_record_at"] and at < pc._review_time(listing["newest_record_at"]):
        return f"read_at predates a record it read ({listing['newest_record_at']})"
    if doc["verdict"] != WORDING_READ_VERDICT:
        return f"the reader's verdict is not {WORDING_READ_VERDICT!r}"
    return None


DECISION_LIMITS = [
    "A PASS means the records are complete, bound and consistent. It does not prove who wrote them: the gate cannot tell a "
    "named reviewer from the producer's alias, and every file it reads can be written by the producer.",
    "Authorship of each review is verified outside the gate (a second party, or the owner's own release decision).",
    "A PASS is not a legal clearance and not legal advice; legal clearance, editorial approval and factual verification "
    "remain separate decisions.",
]


def _compute(title_root, film_path, repo_root=None, now=None) -> dict:
    """Everything of the decision document except decided_at and decision_sha256. CR8-07: malformed input never raises; any
    unexpected error in a record becomes a HOLD on every gate that says the records are malformed."""
    try:
        return _compute_body(title_root, film_path, repo_root, now)
    except Refused:
        raise
    except Exception as exc:                       # noqa: BLE001 - a malformed record must hold, not crash the decision
        return _malformed(title_root, film_path, repo_root, exc)


def _malformed(title_root, film_path, repo_root, exc):
    root, film = Path(title_root).resolve(), Path(film_path).resolve()
    repo = find_repo_root(root)
    reader = _Reader(root, repo)
    try:
        active = json.loads(reader.path(REPO + POLICY).read_text(encoding="utf-8"))["whitelist"]
        film_rel = film.relative_to(root).as_posix()
        reader.note(REPO + POLICY)
        reader.note(film_rel)
    except (AttributeError, OSError, ValueError, KeyError, TypeError):
        raise Refused(f"{POLICY} with a whitelist of active regions is required") from None
    why = f"malformed records: the gate could not read them safely ({type(exc).__name__}); every gate holds"
    gates = [_gate(g, "HOLD", [], [why]) for g in GATES]
    regions = {c: "HELD" for c in active}
    return {"schema": SCHEMA, "title": root.name, "film": {"path": film_rel, "sha256": reader.seen[film_rel], "bytes": film.stat().st_size},
            "verdict": "HOLD", "regions": regions, "gates": gates, "disclosure": None, "attribution": [], "publication": {},
            "evidence_sha256": dict(sorted(reader.seen.items())), "records_relied_on": [], "unchecked_evidence": [],
            "hash_only_evidence": [], "limits": list(DECISION_LIMITS), "tool": {"module": "eav.releasegate", "rules": RULES},
            "person_must_read": [], "exempted_quotations": [],
            "wording_read_list": {"sha256": None, "count": 0, "gates": {}, "opened_required": [], "files": {}, "entries": [], "newest_record_at": None}}


def _must_read(reader):
    """Rules 10: what a person must read before relying on a PASS, because the gate can check form and binding but not that
    what the files say is true. Every registered record a PASS rests on, with every file it cites; every row whose bytes are
    attested by a file; every row declared the same asset as another; every clause-route row with its licence page and the
    licence or model-card files its reviews cite; the platform-label page. A PASS is necessary and never sufficient."""
    out = []
    for rec in reader.relied.values():
        files = {rec["path"]} | set(reader.relied_cites.get((rec["path"], rec["item"]), ()))
        out.append({"kind": "review_record", "id": f"{rec['item']} <- {rec['path']}", "files": sorted(files)})
    for ident, rel in reader.attested.items():
        out.append({"kind": "attested_row", "id": ident, "files": [rel]})
    for ident, (twin, why) in reader.twins.items():
        out.append({"kind": "same_asset_as", "id": f"{ident} = {twin}" + ("" if why is None else " (not accepted)"), "files": []})
    for ident, files in reader.clause_files.items():
        out.append({"kind": "clause_route_row", "id": ident, "files": list(files)})
    if reader.label_page:
        out.append({"kind": "platform_label_page", "id": reader.label_page, "files": [reader.label_page]})
    return sorted(out, key=lambda e: (e["kind"], e["id"]))


def _compute_body(title_root, film_path, repo_root=None, now=None) -> dict:
    root = Path(title_root).resolve()
    film = Path(film_path).resolve()
    repo = find_repo_root(root)
    if repo_root is not None and Path(repo_root).resolve() != (_TRUSTED_REPO.resolve() if _TRUSTED_REPO is not None else None):
        raise Refused("repo_root cannot replace the canonical publication policy")
    if not film.is_file():
        raise Refused(f"there is no film file at {film_path}")
    try:
        film_rel = film.relative_to(root).as_posix()
    except ValueError:
        raise Refused("the film must be inside its title root") from None
    reader = _Reader(root, repo)
    try:
        policy = json.loads(reader.path(REPO + POLICY).read_text(encoding="utf-8"))
        active = policy["whitelist"]
        assert isinstance(active, list) and active and len(set(active)) == len(active)
        assert all(isinstance(r, str) and re.fullmatch(r"[A-Z]{2}", r) for r in active)
    except (AttributeError, OSError, ValueError, KeyError, TypeError, AssertionError):
        raise Refused(f"{POLICY} with a whitelist of active regions is required") from None
    reader.note(REPO + POLICY)
    reader.note(film_rel)
    film_sha = reader.seen[film_rel]
    script_gates = ("script.facts", "script.originality", "script.ownership", "regions.eligibility", "narration.verification")
    block_gates = {"factual_verification": "script.facts", "originality": "script.originality",
                   "ownership": "script.ownership"}
    reader.film_sha = film_sha
    from . import publication_contract
    instant = publication_contract._time(now) if isinstance(now, str) else now
    reader.now = instant if isinstance(instant, datetime) and instant.tzinfo is not None else datetime.now(timezone.utc)
    declared, _why = reader.json("rights/assets.json", ASSETS_SCHEMA)          # the id the title declares (R3): never the folder name
    reader.title_id = declared.get("title") if isinstance(declared, dict) and _text(declared.get("title")) else None
    # CR8-04: the producer the title declares is the top-level `producer` of rights/assets.json (no other title file names one);
    # a title that declares none leaves every registered record unbound to a producer, so it holds.
    reader.producer = declared.get("producer") if isinstance(declared, dict) and _text(declared.get("producer")) else None
    reader.manifest_index = _manifest_index(root)
    # RC11-01: the captured sources a quotation may rest on come from the asset ledger, read before any review is judged
    _ledger, _why = reader.json("rights/assets.json", ASSETS_SCHEMA)
    reader.captures = publication_contract.capture_bindings(_ledger.get("assets") if isinstance(_ledger, dict) else None,
                                                          reader.now)
    gates = [_prove_gate(reader, root, film_sha)]

    # the script: five separate decisions; the owner's approval of the wording is editorial_approval only
    src = "rights/script-clearance.json"
    with reader.for_gates(*script_gates):
        clearance, why = reader.json(src, CLEARANCE_SCHEMA)
    decisions = {}
    script_sha = None
    script_open = []
    if clearance is None:
        script_open = [why]
    else:
        script = clearance.get("script") if isinstance(clearance.get("script"), dict) else {}
        script_sha = script.get("sha256")
        with reader.for_gates(*script_gates):
            held = reader.note(str(script.get("path") or ""))
        if not held or reader.seen[script["path"]] != script_sha:
            script_open = ["the script file is not the one the clearance record names by hash"]
            script_sha = None
        elif not reader.path(script["path"]).read_bytes().strip():          # CR8-06: nothing was cleared
            script_open = ["the script file is empty, so nothing was cleared"]
            script_sha = None
        for name in CLEARANCE_DECISIONS:
            with reader.for_gates(block_gates.get(name, "regions.eligibility")):
                decisions[name] = _decision(reader, clearance.get(name), name, src,
                                            {"decision": name, "script_sha256": script_sha, "regions": active})
    for gid, name in (("script.facts", "factual_verification"), ("script.originality", "originality"),
                      ("script.ownership", "ownership")):
        status, opens = decisions.get(name, ("HOLD", []))
        if script_open and status != "FAIL":
            status = "HOLD"
        gates.append(_gate(gid, status, [src], script_open + opens))

    # assets, by kind
    asrc = "rights/assets.json"
    assets, why = reader.json(asrc, ASSETS_SCHEMA)
    rows = assets.get("assets") if assets and isinstance(assets.get("assets"), list) else []
    none_used = assets.get("none_used") if assets and isinstance(assets.get("none_used"), dict) else {}
    publication_contract.note_asset_kinds(reader, rows)
    counts, by_id = {}, {}
    for row in rows:
        if isinstance(row, dict) and isinstance(row.get("id"), str):
            counts[row["id"]] = counts.get(row["id"], 0) + 1
            by_id.setdefault(row["id"], row)
    reader.dup_ids = {i for i, n in counts.items() if n > 1}          # CR10-01: a duplicated id holds every row that has it
    for row in rows:                                    # CR9-05: one sha256 claimed by different assets
        if isinstance(row, dict) and _SHA.match(str(row.get("sha256"))):
            twin = row.get("same_asset_as")      # a row may declare that it is the same asset as another row with this sha256
            why = _twin_problem(row, twin, by_id, counts) if "same_asset_as" in row else None
            if "same_asset_as" in row:
                reader.twins[str(row.get("id"))] = (twin, why)
            reader.sha_owners.setdefault(row["sha256"], set()).add(
                twin if "same_asset_as" in row and why is None else str(row.get("id")))
    judged = []
    for row in rows:
        kind = row.get("kind") if isinstance(row, dict) else None
        gate = kind + ".licence" if kind in ("voice", "music", "sound") else "assets.rights"
        with reader.for_gates(gate, "regions.eligibility"):
            judged.append((row, *_asset_problems(reader, row)))

    def kind_gate(gid, kinds, may_be_absent):
        if assets is None:
            return _gate(gid, "HOLD", [asrc], [why])
        mine = [(s, o) for row, s, o in judged if isinstance(row, dict) and row.get("kind") in kinds]
        opens = [x for _, o in mine for x in o]
        if not mine:
            stated = may_be_absent and all(isinstance(none_used.get(k), str) and none_used[k].strip() for k in kinds)
            if stated:                    # rules 7: "none is used" is a claim too; a registered review of the master backs it
                with reader.for_gates(gid):
                    verdict, reasons = _decision(reader, {"status": "PASS", "by": "the none_used record", "at": "recorded",
                                                          "open": [], "evidence": assets.get("none_used_review")},
                                                 "none_used", asrc,
                                                 {"decision": "none_used", "master_sha256": film_sha}, synthetic=True)
                return _gate(gid, verdict, [asrc], reasons)
            return _gate(gid, "HOLD", [asrc], [f"no {' or '.join(kinds)} row, and the record does not state that none is used"])
        return _gate(gid, _worst([s for s, _ in mine]), [asrc], opens)

    broken = [(s, o) for row, s, o in judged if not isinstance(row, dict) or row.get("kind") not in ASSET_KINDS]
    g = kind_gate("assets.rights", tuple(k for k in ASSET_KINDS if k not in ("voice", "music", "sound")), False)
    if broken:
        g = _gate("assets.rights", _worst([g["status"]] + [s for s, _ in broken]), [asrc],
                  g["open"] + [x for _, o in broken for x in o])
    gates.append(g)
    gates.append(kind_gate("voice.licence", ("voice",), False))
    gates.append(kind_gate("music.licence", ("music",), True))
    gates.append(kind_gate("sound.licence", ("sound",), True))

    # narration: two recognisers on the selected takes AND a recorded hearing
    nsrc = "voice/narration-verification.json"
    reader.context = frozenset(("narration.verification",))
    narr, why = reader.json(nsrc, NARRATION_SCHEMA)
    if narr is None:
        gates.append(_gate("narration.verification", "HOLD", [nsrc], [why]))
    else:
        opens, status = [], "PASS"
        both = narr.get("differences_heard_by_both")
        hearing = narr.get("hearing") if isinstance(narr.get("hearing"), dict) else {}
        takes = narr.get("takes")
        if type(both) is not int or both < 0:        # a bool, a float, a string and a negative are not a count
            status, opens = "HOLD", opens + ["the count of differences heard by both recognisers is not a recorded whole number"]
        elif both > 0:
            status, opens = "FAIL", opens + [f"{both} difference(s) from the script heard by both recognisers"]
        if (not isinstance(narr.get("recognisers"), list)
                or not all(isinstance(x, str) and x.strip() for x in narr.get("recognisers", []))
                or len(set(narr.get("recognisers") or [])) < 2):
            status, opens = _worst([status, "HOLD"]), opens + ["fewer than two independent recognisers"]
        if not isinstance(takes, list) or not takes or not all(
                isinstance(t, dict) and _SHA.fullmatch(str(t.get("sha256")))
                and reader.note(t.get("path")) and reader.seen.get(t.get("path")) == t.get("sha256") for t in takes):
            status, opens = _worst([status, "HOLD"]), opens + ["the selected takes are not listed by sha256"]
        nscript = narr.get("script") if isinstance(narr.get("script"), dict) else {}
        cleared_path = (clearance.get("script") or {}).get("path") if isinstance((clearance or {}).get("script"), dict) else None
        if script_sha is None or nscript.get("sha256") != script_sha or not _text(nscript.get("path")) \
                or nscript.get("path") != cleared_path:
            status, opens = _worst([status, "HOLD"]), opens + ["verified against a script other than the cleared one"]
        if isinstance(takes, list) and not all(isinstance(t, dict) and _text(t.get("id")) for t in takes):
            status, opens = _worst([status, "HOLD"]), opens + ["a selected take has no id"]
        if hearing.get("status") == "FAIL":
            status, opens = "FAIL", opens + ["the recorded hearing failed the narration"]
        elif (hearing.get("status") != "PASS" or hearing.get("kind") not in HEARERS or not hearing.get("by")
              or not hearing.get("at")):
            status, opens = _worst([status, "HOLD"]), opens + [
                "no recorded hearing by a listener or an authorised audio model"]
        else:                    # rules 7: the hearing is a judgement; a registered review of this narration backs it
            heard, why = _decision(reader, dict(hearing, open=[]), "narration hearing", nsrc,
                                   {"decision": "narration_hearing", "narration_sha256": _narration_sha(script_sha, takes)})
            status, opens = _worst([status, heard]), opens + why
        if status == "PASS":          # CR9-04: the top level of the record, not only the hearing, is scanned too
            for where, why in publication_contract.tripwire(_scan_view({k: v for k, v in narr.items() if k != "hearing"}))[:4]:
                status, opens = "HOLD", opens + [f"{where}: {why}, which cannot sit under a PASS"]
        gates.append(_gate("narration.verification", status, [nsrc], opens))

    # disclosure and credits, checked against the assets record
    dsrc = "rights/disclosure.json"
    reader.context = frozenset(("disclosure.attribution",))
    disc, why = reader.json(dsrc, DISCLOSURE_SCHEMA)
    disclosure, attribution = None, []
    if disc is None:
        gates.append(_gate("disclosure.attribution", "HOLD", [dsrc], [why]))
    else:
        opens, status = [], "PASS"
        good = [row for row in rows if isinstance(row, dict)]
        credits = disc.get("description_credits") if isinstance(disc.get("description_credits"), list) else []
        label = disc.get("platform_label")
        if not isinstance(disc.get("synthetic_voice"), bool) or not _text(disc.get("synthetic_or_altered_picture")) \
                or not isinstance(label, dict) or not isinstance(label.get("required"), bool):
            status, opens = "HOLD", opens + ["synthetic voice, synthetic or altered picture, or the platform label is not stated"]
        if disc.get("synthetic_voice") is False and any(r.get("kind") == "voice" and r.get("ai_generated") is True
                                                        for r in good):
            status, opens = "FAIL", opens + ["the voice is recorded as AI-generated and the disclosure says it is not"]
        made = [r for r in good if r.get("kind") in SOUND_KINDS and (r.get("ai_generated") is True
                                                                       or r.get("origin") in MODEL_MADE)]
        if made and disc.get("synthetic_music_or_sound") is False:
            status, opens = "FAIL", opens + ["music or sound is recorded as model-made and the disclosure says it is not"]
        elif made and disc.get("synthetic_music_or_sound") is not True:
            status, opens = _worst([status, "HOLD"]), opens + ["model-made music or sound is not disclosed "
                                                              "(synthetic_music_or_sound)"]
        for row in good:
            line = row.get("attribution")
            if line and line not in credits:
                status, opens = _worst([status, "HOLD"]), opens + [f"{row.get('id')}: its credit line is not in the description credits"]
        if assets is None:
            status, opens = _worst([status, "HOLD"]), opens + ["no assets record to check the credits against"]
        # CR9-04: every string of the disclosure record is scanned (the picture text included); CR9-08: its types are checked
        for where, why in publication_contract.tripwire(_scan_view({k: v for k, v in disc.items() if k != "review_evidence"}))[:4]:
            status, opens = _worst([status, "HOLD"]), opens + [f"{where}: {why}, which cannot sit under a PASS"]
        if "on_screen_credits" in disc and not (isinstance(disc["on_screen_credits"], list)
                                                and all(isinstance(x, str) for x in disc["on_screen_credits"])):
            status, opens = _worst([status, "HOLD"]), opens + ["on_screen_credits is not a list of strings (type error)"]
        if isinstance(label, dict) and label.get("required") is True:     # CR9-04: a required label needs its page on record
            page = label.get("page")
            if not _text(page) or publication_contract._located(reader, page) is not None or page.startswith(REPO) \
                    or not reader.note(page):
                status, opens = _worst([status, "HOLD"]), opens + [
                    "the platform label is required but platform_label.page is not a text naming a plain file inside the title"]
            else:                  # CR10-05: a real page of text, not the master or a media file, that the tripwire reads
                reader.label_page = page
                body = publication_contract._plain_text(reader, page)
                if reader.seen.get(page) == film_sha or page.replace("\\", "/").lstrip("./").split("/")[0] == "media":
                    why = "may not be the master film or a file under media/"
                elif body is None or not body.strip():
                    why = "must be a non-empty UTF-8 text file"
                else:
                    why = None
                    for where, bad in publication_contract.tripwire(body)[:3]:
                        status, opens = _worst([status, "HOLD"]), opens + [f"platform_label.page: {bad}, which cannot sit under a PASS"]
                if why:
                    status, opens = _worst([status, "HOLD"]), opens + [f"platform_label.page {why}"]
        if status == "PASS":     # rules 7: a registered review of the master backs the disclosure
            checked, why = _decision(reader, {"status": "PASS", "by": "the disclosure record", "at": "recorded", "open": [],
                                              "evidence": disc.get("review_evidence")}, "disclosure", dsrc,
                                     {"decision": "disclosure", "master_sha256": film_sha}, synthetic=True)
            status, opens = _worst([status, checked]), opens + why
        disclosure = {k: disc.get(k) for k in ("synthetic_voice", "synthetic_or_altered_picture", "platform_label")}
        if "synthetic_music_or_sound" in disc:
            disclosure["synthetic_music_or_sound"] = disc["synthetic_music_or_sound"]
        attribution = [str(c) for c in credits]
        gates.append(_gate("disclosure.attribution", status, [dsrc, asrc], opens))

    reader.context = frozenset(GATES)            # the contract layer: what it reads is every gate's (over-inclusion only)
    # regions: the policy's active list, each needs the script's legal and editorial decisions and every asset there
    legal, legal_open = decisions.get("legal_release", ("HOLD", ["legal_release: no decision recorded"]))
    editorial, editorial_open = decisions.get("editorial_approval", ("HOLD", ["editorial_approval: no decision recorded"]))
    legal_block = clearance.get("legal_release") if isinstance(clearance, dict) else None
    per_region = legal_block.get("regions") if isinstance(legal_block, dict) else None
    malformed_regions = per_region is not None and not isinstance(per_region, dict)
    regions, ropen = {}, list(script_open) + legal_open + editorial_open
    for code in active:
        state = "ELIGIBLE"
        if legal == "FAIL":
            state = "BLOCKED"
        elif legal != "PASS" or editorial != "PASS" or script_open or assets is None or not rows or malformed_regions:
            state = "HELD"
        if isinstance(per_region, dict) and per_region.get(code) != "PASS" and state == "ELIGIBLE":
            state = "BLOCKED" if per_region.get(code) == "FAIL" else "HELD"
            ropen.append(f"{code}: the script's legal release is {per_region.get(code) or 'not recorded'} there")
        for row, s, _ in judged:
            where = row.get("regions") if isinstance(row, dict) else None
            covered = where == "all-active" or (isinstance(where, list) and code in where)
            if s == "FAIL" and state != "BLOCKED":
                state = "BLOCKED"
            elif (s != "PASS" or not covered) and state == "ELIGIBLE":
                state = "HELD"
                if not covered:
                    ropen.append(f"{code}: {row.get('id') if isinstance(row, dict) else 'an asset'} is not cleared there")
        regions[code] = state
    rstatus = "FAIL" if "BLOCKED" in regions.values() else "PASS" if all(v == "ELIGIBLE" for v in regions.values()) else "HOLD"
    if rstatus != "PASS" and not ropen:
        ropen = ["an asset is not cleared in every active region (see assets.rights)"]
    gates.append(_gate("regions.eligibility", rstatus, [src, asrc, REPO + POLICY], ropen if rstatus != "PASS" else []))

    from . import publication_contract
    extra = publication_contract.evaluate(reader, film_sha, active,
                                          now=now if now is not None else datetime.now(timezone.utc))
    for g in gates:
        addition = extra["gates"][g["id"]]
        g["status"] = _worst([g["status"], addition["status"]])
        g["evidence"] = sorted(set(g["evidence"] + addition["evidence"]))
        g["open"] = list(dict.fromkeys(g["open"] + addition["open"]))
    wording = _wording_list(reader, gates)           # rules 14: after every read; this step can only add a hold
    problem = _wording_read_problem(reader, wording) if wording["files"] else None
    if problem is not None:
        for g in gates:
            if g["status"] == "PASS":
                g["status"] = "HOLD"
                g["open"] = g["open"] + [f"{NOT_READ}: {problem}; wording_read_list sha256 {wording['sha256']}"]
    reader.stable()
    order = {g: i for i, g in enumerate(GATES)}
    gates.sort(key=lambda g: order[g["id"]])
    return {"schema": SCHEMA, "title": root.name, "person_must_read": _must_read(reader),
            "wording_read_list": wording,
            "exempted_quotations": [{"item": i, "source_sha256": h, "text": t} for i, h, t in sorted(reader.exempted)],
            "film": {"path": film_rel, "sha256": film_sha, "bytes": film.stat().st_size},
            "verdict": verdict_of(gates, regions), "regions": regions, "gates": gates, "disclosure": disclosure,
            "attribution": attribution, "publication": extra["publication"],
            "evidence_sha256": dict(sorted(reader.seen.items())),
            "records_relied_on": sorted(reader.relied.values(), key=lambda r: (r["path"], r["item"])),   # R3: what each PASS rests on
            "unchecked_evidence": sorted(reader.unchecked),     # CR6-09: evidence no registered schema read; counts for nothing
            "hash_only_evidence": sorted((set(reader.seen) - reader.parsed - reader.unchecked - {r["path"] for r in reader.relied.values()})
                                         | reader.hash_only_rows),
            "limits": list(DECISION_LIMITS),
            "tool": {"module": "eav.releasegate", "rules": RULES}}


def verdict_of(gates, regions) -> str:
    """FAIL if any gate fails; HOLD if any holds, a mandatory gate is absent or a region is not ELIGIBLE; else PASS."""
    by_id = {g.get("id"): g.get("status") for g in gates if isinstance(g, dict)}
    statuses = [by_id.get(g) for g in GATES]
    if "FAIL" in statuses:
        return "FAIL"
    if any(s != "PASS" for s in statuses) or not regions or any(v != "ELIGIBLE" for v in regions.values()):
        return "HOLD"
    return "PASS"


def decision_path(title_root, film_sha256) -> Path:
    return Path(title_root) / "release" / f"decision-{film_sha256[:12]}.json"


def decide(title_root, film_path, repo_root=None, now=None, write=True) -> dict:
    """Recompute every gate from the records and write the decision. Takes no status from its caller."""
    doc = _compute(title_root, film_path, repo_root, now=now)
    doc["decided_at"] = now or datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%MZ")
    doc["decision_sha256"] = decision_sha256(doc)
    if write:
        receipt = seal_evidence(Path(title_root).resolve(), doc)
        root = Path(title_root).resolve()
        _write_once(root, ".local/release-evidence/decisions/" + doc["decision_sha256"] + ".json",
                    json.dumps(receipt, sort_keys=True).encode())
        out = decision_path(root, doc["film"]["sha256"])
        _atomic_record(root, out.relative_to(root),
                       (json.dumps(doc, indent=1, ensure_ascii=False) + "\n").encode())
    return doc


def verify_decision(decision_path, film_path, repo_root=None, now=None) -> dict:
    """{"ok", "verdict", "film_sha256", "reasons"}: ok only for a current PASS of the exact master at film_path.

    Pure: reads files, writes nothing, does not raise on bad content. The gates are recomputed from the records as they
    are now and must equal the document's, so a decision written or edited by hand, and one whose evidence changed, are
    refused."""
    out = {"ok": False, "verdict": None, "film_sha256": None, "reasons": []}
    try:
        path = Path(decision_path).resolve()
        raw_decision = path.read_bytes()
        doc = json.loads(raw_decision)
    except (OSError, ValueError):
        out["reasons"].append("the decision file is missing or not readable JSON")
        return out
    if not isinstance(doc, dict) or doc.get("schema") != SCHEMA:
        out["reasons"].append(f"not a {SCHEMA} document")
        return out
    out["verdict"] = doc.get("verdict") if doc.get("verdict") in STATUSES else None
    try:
        if doc.get("decision_sha256") != decision_sha256(doc):
            out["reasons"].append("decision_sha256 does not match the document")
        if (doc.get("tool") or {}).get("rules") != RULES:
            out["reasons"].append("the decision was made under other rules; decide again")
        root = path.parent.parent
        current = _compute(root, film_path, repo_root, now=now)
        out["film_sha256"] = current["film"]["sha256"]
        if (doc.get("film") or {}).get("sha256") != current["film"]["sha256"]:
            out["reasons"].append("the film at film_path is not the master this decision is about")
        if doc.get("evidence_sha256") != current["evidence_sha256"]:
            out["reasons"].append("evidence changed since the decision (stale); decide again")
        if doc.get("regions") != current["regions"] or list(doc.get("regions") or {}) != list(current["regions"]):
            out["reasons"].append("the regions are not the publication policy's active regions as they are now")
        if doc.get("gates") != current["gates"] or [g.get("id") for g in doc.get("gates") or []] != list(GATES):
            out["reasons"].append("the gates are not what the records give now")
        if doc.get("verdict") != current["verdict"] or doc.get("verdict") != verdict_of(doc.get("gates") or [], doc.get("regions") or {}):
            out["reasons"].append("the verdict is not the one the gates and regions give")
        derived = {k: v for k, v in doc.items() if k not in ("decided_at", "decision_sha256")}
        if derived != current:                # every derived field: title, film, disclosure, attribution, tool, ...
            fields = sorted(k for k in set(derived) | set(current) if derived.get(k) != current.get(k))
            out["reasons"].append("the decision differs from what the records give now in: " + ", ".join(fields))
        if not isinstance(doc.get("decided_at"), str) or set(doc) != set(current) | {"decided_at", "decision_sha256"}:
            out["reasons"].append("the decision has missing or extra fields")
        if doc.get("verdict") != "PASS":
            out["reasons"].append(f"the verdict is {doc.get('verdict')}, not PASS")
        pin = root / ".local" / "release-evidence" / "decisions" / (str(doc.get("decision_sha256")) + ".json")
        receipt = json.loads(pin.read_bytes())
        if not verify_evidence_bundle(root, receipt):
            out["reasons"].append("the sealed documentary evidence package is absent or altered")
        else:
            sealed = json.loads((root / receipt["path"]).read_bytes())
            if sealed.get("decision") != doc:
                out["reasons"].append("the sealed package is for another decision")
    except Refused as e:
        out["reasons"].append(str(e))
    except Exception as e:                    # a verifier never raises on bad content: anything unexpected is a refusal
        out["reasons"].append(f"the decision cannot be verified ({type(e).__name__})")
    out["ok"] = not out["reasons"]
    if out["ok"]:
        out["decision_file_sha256"] = hashlib.sha256(raw_decision).hexdigest()
        out["decision_sha256"] = doc["decision_sha256"]
    return out


def verify_publication(decision_path, film_path, metadata, channel_id=None,
                       platform="youtube", repo_root=None, now=None):
    """The publication boundary: bind the actual request and account to current evidence.

    This is readiness verification, never standing publication consent. The transport
    must enforce its separate owner authorization and private/public operation rules.
    """
    try:
        before = Path(decision_path).read_bytes()
    except OSError:
        before = None
    out = verify_decision(decision_path, film_path, repo_root=repo_root, now=now)
    out["publication"] = {}
    if not out["ok"]:
        return out
    try:
        after = Path(decision_path).read_bytes()
        if before != after or hashlib.sha256(after).hexdigest() != out.get("decision_file_sha256"):
            raise Refused("decision changed during publication verification")
        doc = json.loads(after)
        if doc.get("decision_sha256") != decision_sha256(doc):
            raise Refused("decision changed after verification")
        publication = dict(doc["publication"])
        digest = hashlib.sha256(json.dumps(metadata, sort_keys=True, ensure_ascii=False,
                                          separators=(",", ":"), allow_nan=False).encode()).hexdigest()
        matches = [x for x in publication["targets"] if x.get("platform") == platform
                   and x.get("channel_id") == channel_id and x.get("metadata_sha256") == digest]
        if len(matches) != 1 or not isinstance(metadata, dict):
            raise Refused("actual publication metadata, platform or account differs from reviewed package")
        publication.update(matches[0])
        publication["evidence_sha256"] = doc["evidence_sha256"]
        out["publication"] = publication
    except (Refused, OSError, ValueError, KeyError, TypeError) as exc:
        out["ok"] = False
        out["reasons"].append(str(exc))
    return out


def publication_guard(decision_path, film_path, metadata, channel_id=None, platform="youtube"):
    """Verify once, then cheaply refuse evidence drift or expiry during an upload.

    No expensive master rehash per chunk. Existing media-descriptor guards still
    protect upload bytes. Any evidence change requires a fresh full verification.
    """
    before = Path(decision_path).read_bytes()
    got = verify_publication(decision_path, film_path, metadata, channel_id, platform)
    if not got["ok"]:
        raise Refused("publication guard refused: " + "; ".join(got["reasons"]))
    if Path(decision_path).read_bytes() != before:
        raise Refused("decision changed while arming publication guard")
    root = Path(decision_path).resolve().parent.parent
    reader = _Reader(root, find_repo_root(root))
    evidence = got["publication"]["evidence_sha256"]
    # The verification already hashed these files. Check once more while arming,
    # closing the check-to-watch race; subsequent checkpoints use only stat tuples.
    for rel, digest in evidence.items():
        if not reader.note(rel) or reader.seen[rel] != digest:
            raise Refused("evidence changed while arming publication guard")
    pin = ".local/release-evidence/decisions/" + json.loads(before)["decision_sha256"] + ".json"
    receipt, error = reader.json(pin, "eav.release-evidence-receipt/1")
    if error:
        raise Refused("sealed evidence receipt is missing or changed")
    if not reader.note(receipt["path"]) or reader.seen[receipt["path"]] != receipt["sha256"]:
        raise Refused("sealed manifest changed while arming publication guard")
    manifest = json.loads(reader.path(receipt["path"]).read_bytes())
    for digest in manifest["snapshots"].values():
        rel = ".local/release-evidence/blobs/" + digest
        if not reader.note(rel) or reader.seen[rel] != digest:
            raise Refused("sealed documentary evidence disappeared")
    decision = Path(decision_path).resolve()
    signature = reader.signature(decision)
    from .publication_contract import _time
    deadline = _time(got["publication"].get("valid_until"))
    if deadline is None:
        raise Refused("publication evidence has no revalidation deadline")

    def checkpoint():
        try:
            reader.stable()
            if reader.signature(decision) != signature:
                raise Refused("release decision changed during transfer")
            if datetime.now(timezone.utc) >= deadline:
                raise Refused("publication evidence expired during transfer")
        except OSError as exc:
            raise Refused("publication evidence disappeared during transfer") from exc
        return True

    checkpoint()
    return checkpoint


def seal_evidence(title_root, decision):
    """Content-addressed, read-only private evidence snapshot; never a legal approval.

    The existing media store retains large media by hash. This copies the documentary
    evidence and records media hashes, avoiding a second copy of every render/model.
    Local permissions are not provider WORM storage: integrity is checked by hashes.
    The .local directory is already excluded by the repository's existing gitignore.
    """
    root = Path(title_root).resolve()
    if decision.get("decision_sha256") != decision_sha256(decision):
        raise Refused("cannot seal an invalid decision")
    reader = _Reader(root, find_repo_root(root))
    media = {".mp4", ".mkv", ".mov", ".wav", ".mp3", ".flac", ".png", ".jpg", ".jpeg", ".exr",
             ".tif", ".tiff", ".webp", ".blend", ".pt", ".safetensors", ".bin", ".npy", ".npz"}
    snapshots, external = {}, {}
    base = root / ".local" / "release-evidence"
    for rel, digest in decision.get("evidence_sha256", {}).items():
        if not reader.note(rel) or reader.seen[rel] != digest:
            raise Refused("evidence changed before sealing: " + rel)
        source = reader.path(rel)
        # a large .tar is a container of rendered frames (media), not a document: hashed above, referenced, never copied
        if source.suffix.lower() in media or (source.suffix.lower() == ".tar" and source.stat().st_size > 32 << 20):
            external[rel] = digest
            continue
        if source.stat().st_size > 32 << 20:
            raise Refused("documentary snapshot exceeds 32 MiB: " + rel)
        raw = source.read_bytes()
        if hashlib.sha256(raw).hexdigest() != digest:
            raise Refused("evidence changed while sealing: " + rel)
        _write_once(root, ".local/release-evidence/blobs/" + digest, raw)
        snapshots[rel] = digest
    reader.stable()
    manifest = {"schema": "eav.release-evidence/1", "decision": decision,
                "snapshots": snapshots, "media_store_references": external}
    raw = (json.dumps(manifest, sort_keys=True, separators=(",", ":"), ensure_ascii=False) + "\n").encode()
    digest = hashlib.sha256(raw).hexdigest()
    target = base / (digest + ".json")
    _write_once(root, target.relative_to(root), raw)
    return {"schema": "eav.release-evidence-receipt/1", "path": str(target.relative_to(root)), "sha256": digest,
            "documentary_snapshots": len(snapshots), "media_references": len(external)}


def verify_evidence_bundle(title_root, receipt):
    """Verify a sealed decision and all preserved documentary bytes without modifying them."""
    try:
        reader = _Reader(Path(title_root).resolve(), find_repo_root(title_root))
        if not isinstance(receipt, dict) or not isinstance(receipt.get("path"), str):
            return False
        rel = receipt["path"]
        if not rel.startswith(".local/release-evidence/") or not reader.note(rel):
            return False
        if reader.seen[rel] != receipt["sha256"]:
            return False
        doc = json.loads(reader.path(rel).read_bytes())
        decision = doc["decision"]
        if doc.get("schema") != "eav.release-evidence/1" or decision.get("decision_sha256") != decision_sha256(decision):
            return False
        if not isinstance(doc.get("snapshots"), dict) or not isinstance(doc.get("media_store_references"), dict):
            return False
        if {**doc["snapshots"], **doc["media_store_references"]} != decision["evidence_sha256"]:
            return False
        for digest in doc["snapshots"].values():
            if not isinstance(digest, str) or not _SHA.fullmatch(digest):
                return False
            rel = ".local/release-evidence/blobs/" + digest
            if not reader.note(rel) or reader.seen[rel] != digest:
                return False
        reader.stable()
        return True
    except (OSError, ValueError, KeyError, TypeError, Refused):
        return False


def record_compliance_event(title_root, event, now=None):
    """Append evidence-backed claim/correction/policy intake. Never contacts a platform.

    The event invalidates the pinned monitoring receipt immediately. A resolution is
    another reviewed event, never deletion of a claim or an automatic dispute.
    Hash chaining detects edits, not rollback of the entire log: retain its head in
    the existing canonical checkpoint/private store, as with the upload journal.
    """
    import fcntl
    from .publication_contract import _time, _hash
    root = Path(title_root).resolve()
    if not isinstance(event, dict):
        raise Refused("a typed event is required")
    if set(event) - {"id", "issue_id", "kind", "state", "review", "resolution"}:
        raise Refused("event contains unsupported fields/actions")
    if any(not isinstance(event.get(k), str) or not re.fullmatch(r"[A-Za-z0-9_.:-]{1,160}", event[k])
           for k in ("id", "issue_id")):
        raise Refused("event and issue IDs are required")
    if event.get("kind") not in ("claim", "takedown", "material_correction", "policy_change"):
        raise Refused("unknown event kind")
    if event.get("state") not in ("open", "resolved", "confirmed_violation"):
        raise Refused("unknown event state")
    instant = _time(now) if now is not None else datetime.now(timezone.utc)
    if instant is None:
        raise Refused("event time must be UTC")
    review = event.get("review")
    if not isinstance(review, dict) or review.get("status") not in ("PASS", "HOLD", "FAIL"):
        raise Refused("event requires a recorded review")
    reviewer = review.get("by")
    when = _time(review.get("at"))
    if not isinstance(reviewer, str) or not reviewer.strip() or when is None or when > instant:
        raise Refused("event review needs a reviewer and nonfuture UTC date")
    reader = _Reader(root, find_repo_root(root))
    references = review.get("evidence")
    if not isinstance(references, list) or not references:
        raise Refused("event review requires hash-bound evidence")
    for ref in references:
        if (not isinstance(ref, dict) or not reader.note(ref.get("path"))
                or reader.seen[ref["path"]] != ref.get("sha256")):
            raise Refused("event review evidence is missing or changed")
    if event["state"] == "resolved":
        if review.get("status") != "PASS" or review.get("open") != []:
            raise Refused("resolved event requires a complete PASS disposition")
        if review.get("lawful_disposition") is not True or not isinstance(review.get("reason"), str) or not review["reason"].strip():
            raise Refused("resolution requires a reasoned lawful disposition")
        if event.get("resolution") not in ("rights_verified", "withdrawn_by_claimant", "correction_verified",
                                           "nonmaterial_change_verified", "authorized_legal_disposition"):
            raise Refused("resolved event requires a supported lawful disposition")
    with _safe_directory(root, "rights") as directory:
        flags = os.O_RDWR | os.O_NOFOLLOW | os.O_NONBLOCK
        try:
            try:
                fd = os.open("publication-events.jsonl", flags | os.O_CREAT | os.O_EXCL, 0o600, dir_fd=directory)
            except FileExistsError:
                # One creator; contenders open the existing inode without creating
                # a replacement if it disappears. Keep the same no-follow guard.
                fd = os.open("publication-events.jsonl", flags, dir_fd=directory)
        except OSError as exc:
            raise Refused("publication event log is unavailable or a symbolic link") from exc
        if not stat.S_ISREG(os.fstat(fd).st_mode) or os.fstat(fd).st_nlink != 1:
            os.close(fd)
            raise Refused("publication event log must be a private regular file")
        with os.fdopen(fd, "r+b") as handle:
            fcntl.flock(handle, fcntl.LOCK_EX)
            raw = handle.read()
            if raw and not raw.endswith(b"\n"):
                raise Refused("event log is truncated; reconcile before writing")
            previous, rows = "0" * 64, []
            for line in raw.splitlines():
                try:
                    row = json.loads(line)
                    digest = row["event_sha256"]
                    if row["previous_sha256"] != previous or digest != _hash({k: v for k, v in row.items() if k != "event_sha256"}):
                        raise ValueError("broken event chain")
                    previous = digest
                    rows.append(row)
                except (ValueError, KeyError, TypeError) as exc:
                    raise Refused("event log integrity failed") from exc
            matches = [row for row in rows if row["id"] == event["id"]]
            if matches:
                old = {k: v for k, v in matches[0].items() if k not in ("at", "previous_sha256", "event_sha256")}
                if old != event:
                    raise Refused("event ID is already bound to different evidence")
                return matches[0]
            earlier = [row for row in rows if row["issue_id"] == event["issue_id"]]
            if earlier and any(row["kind"] != event["kind"] for row in earlier):
                raise Refused("issue ID cannot change kind")
            reader.stable()
            row = {**event, "at": instant.isoformat(), "previous_sha256": previous}
            row["event_sha256"] = _hash(row)
            handle.seek(0, os.SEEK_END)
            handle.write((json.dumps(row, sort_keys=True, ensure_ascii=False, separators=(",", ":")) + "\n").encode())
            handle.flush()
            os.fsync(handle.fileno())
            return row


def revalidate_sources(title_root, fetch=None, now=None):
    """Re-fetch pinned public policy/licence pages once each; changes open HOLD events.

    This does not decide whether new terms apply retroactively. A changed response,
    including a dynamic page, requires a recorded materiality/rights disposition.
    No retries, paid API requests, account credentials or automatic disputes.
    Existing scheduling may call this function; it does not start a second scheduler.
    """
    from urllib.parse import unquote, urlsplit, parse_qsl, unquote
    from urllib.request import Request, urlopen
    from .publication_contract import _time, _hash
    allowed = {"support.google.com", "www.youtube.com", "developers.google.com", "about.fb.com",
               "www.facebook.com", "srt.facebook.com", "help.instagram.com", "www.meta.com",
               "transparency.meta.com", "elevenlabs.io", "www.anthropic.com", "docs.anthropic.com",
               "runwayml.com", "docs.dev.runwayml.com", "help.runwayml.com", "huggingface.co",
               "github.com", "raw.githubusercontent.com", "www.nasa.gov", "science.nasa.gov",
               "visibleearth.nasa.gov", "www.noaa.gov", "www.blender.org", "spdx.org",
               "creativecommons.org", "www.gutenberg.org", "bn.wikisource.org", "wikisource.org",
               "www.wipo.int", "www.legislation.gov.uk", "www.indiacode.nic.in", "sso.agc.gov.sg",
               "www.ipophil.gov.ph", "www.ipthailand.go.th"}

    def safe(url):
        u = urlsplit(url)
        if (u.scheme != "https" or u.hostname not in allowed or u.username or u.password
                or u.port not in (None, 443) or u.fragment):
            raise Refused("not an admitted public rights/policy source")
        harmless = {"hl", "lang", "language", "oldid", "title", "action", "download", "tab", "revision",
                    "inline", "view", "section", "sectionid", "provids", "validdate", "docdate", "viewtype", "actid", "id"}
        for key, value in parse_qsl(u.query, keep_blank_values=True, errors="strict"):
            for _ in range(4):
                decoded = unquote(key, errors="strict")
                if decoded == key:
                    break
                key = decoded
            if key.casefold() not in harmless:
                raise Refused("source URL query is not an admitted public-document parameter")
        return url

    def public_fetch(url):
        # Reject redirects before following them, including private/account hosts.
        import urllib.request
        class Redirect(urllib.request.HTTPRedirectHandler):
            def redirect_request(self, req, fp, code, msg, headers, newurl):
                safe(newurl)
                return super().redirect_request(req, fp, code, msg, headers, newurl)
        opener = urllib.request.build_opener(Redirect())
        with opener.open(Request(safe(url), headers={"User-Agent": "Earnalism-rights-revalidation/1"}), timeout=20) as response:
            if response.status != 200:
                raise Refused("source did not return HTTP200")
            raw = response.read((10 << 20) + 1)
            if not raw or len(raw) > 10 << 20:
                raise Refused("source body is empty or exceeds 10 MiB")
            return raw

    instant = _time(now) if now is not None else datetime.now(timezone.utc)
    if instant is None:
        raise Refused("source verification time must be UTC")
    root = Path(title_root).resolve()
    reader = _Reader(root, find_repo_root(root))
    contract, why = reader.json("rights/publication-contract.json", "eav.publication-contract/1")
    assets, awhy = reader.json("rights/assets.json", ASSETS_SCHEMA)
    if why or awhy:
        raise Refused(why or awhy)
    sources = []
    for p in contract.get("policies", []):
        if isinstance(p, dict):
            sources.append(("policy:" + str(p.get("id")), p.get("url"), p.get("snapshot")))
    for a in assets.get("assets", []):
        if isinstance(a, dict):
            ref = a.get("licence_evidence")
            sources.append(("licence:" + str(a.get("id")), ref.get("url") if isinstance(ref, dict) else None, ref))
    if not sources:
        raise Refused("no sources are pinned for revalidation")
    results, cached = [], {}
    folder = root / ".local" / "source-checks"
    for ident, url, ref in sources:
        if (not isinstance(ref, dict) or not reader.note(ref.get("path"))
                or reader.seen[ref["path"]] != ref.get("sha256")):
            raise Refused("source snapshot is absent/changed: " + ident)
        safe(url)  # Also applies to injected transports: no implicit extra authority.
        if url not in cached:
            try:
                raw = (fetch or public_fetch)(url)
                if not isinstance(raw, bytes) or not raw or len(raw) > 10 << 20:
                    raise Refused("source response is not a bounded body")
                cached[url] = raw
            except Exception:
                cached[url] = None
        raw = cached[url]
        digest = hashlib.sha256(raw).hexdigest() if raw is not None else None
        status = "UNCHANGED" if digest == ref["sha256"] else "UNAVAILABLE" if raw is None else "CHANGED"
        record = {"schema": "eav.source-revalidation/1", "id": ident, "url": url,
                  "expected_sha256": ref["sha256"], "observed_sha256": digest,
                  "checked_at": instant.isoformat(), "status": status}
        if raw is not None:
            body = folder / (digest + ".snapshot")
            _write_once(root, body.relative_to(root), raw)
            record["snapshot"] = {"path": body.relative_to(root).as_posix(), "sha256": digest}
        serialized = (json.dumps(record, sort_keys=True, separators=(",", ":")) + "\n").encode()
        record_sha = hashlib.sha256(serialized).hexdigest()
        report = folder / (record_sha + ".json")
        _write_once(root, report.relative_to(root), serialized)
        if status != "UNCHANGED":
            review = {"status": "HOLD", "by": "eav.releasegate.source-revalidation",
                      "at": instant.isoformat(), "evidence": [{"path": report.relative_to(root).as_posix(), "sha256": record_sha}],
                      "open": [status + ": review applicability/materiality before publication"],
                      "reason": "Response identity changed or could not be established; no retroactivity or infringement verdict inferred."}
            record_compliance_event(root, {"id": "source-" + record_sha, "issue_id": "source-" + _hash(url),
                                          "kind": "policy_change", "state": "open", "review": review}, now=instant.isoformat())
        results.append(record)
    reader.stable()
    return {"ok": all(r["status"] == "UNCHANGED" for r in results), "sources": results}


def add_parsers(sub) -> None:
    s = sub.add_parser("release-gate", help="recompute or verify the same eleven gates for one exact master; never publish")
    s.add_argument("--title-root", required=True)
    s.add_argument("--film", required=True)
    s.add_argument("--verify", action="store_true")
    s.add_argument("--metadata", help="JSON of the actual platform request, not its review wrapper")
    s.add_argument("--account-id", help="exact reviewed destination account/channel")
    s.add_argument("--platform", choices=("youtube", "instagram"), default="youtube")
    s.add_argument("--export-package", action="store_true", help="with --verify/--metadata/--account-id: write the verified final manual package under release/; no upload")
    s.add_argument("--revalidate-sources", action="store_true", help="one bounded public-source recheck; changed/unavailable sources open HOLD events")
    s.add_argument("--record-event", help="JSON of evidence-backed claim/takedown/correction/policy intake; never dispute")


def cmd(args) -> int:
    """Use the existing CLI route for final export, source rechecks and claim intake."""
    try:
        operations = sum(bool(getattr(args, key, None)) for key in ("revalidate_sources", "record_event"))
        if operations and (operations > 1 or args.verify or getattr(args, "export_package", False)):
            raise Refused("select one intake/revalidation operation, or verification/export")
        if getattr(args, "record_event", None):
            event = json.loads(Path(args.record_event).read_bytes())
            row = record_compliance_event(args.title_root, event)
            print("compliance event recorded: " + row["id"] + "; no platform action taken")
            return 0
        if getattr(args, "revalidate_sources", False):
            result = revalidate_sources(args.title_root)
            for source in result["sources"]:
                print(source["id"] + ": " + source["status"])
            print("Changed or unavailable evidence requires review, not an automatic rights verdict.")
            return 0 if result["ok"] else 1
        metadata_file = getattr(args, "metadata", None)
        account = getattr(args, "account_id", None)
        export = getattr(args, "export_package", False)
        if bool(metadata_file) != bool(account) or export and not (args.verify and metadata_file and account):
            raise Refused("final package verification requires --verify, actual --metadata and --account-id")
        if metadata_file and not args.verify:
            raise Refused("metadata is verified against a freshly decided package with --verify")
        if args.verify:
            film_sha = _sha_file(args.film)
            path = decision_path(Path(args.title_root).resolve(), film_sha)
            metadata = json.loads(Path(metadata_file).read_bytes()) if metadata_file else None
            got = (verify_publication(path, args.film, metadata, channel_id=account, platform=getattr(args, "platform", "youtube"))
                   if metadata_file else verify_decision(path, args.film))
            print(f"release decision for {film_sha[:12]}: {'current PASS' if got['ok'] else 'NOT a current PASS'}")
            for reason in got["reasons"]:
                print("  - " + reason)
            if not got["ok"]:
                return 1
            if export:
                from . import social
                manifest = social.manual_export(args.title_root, args.film, decision_path=path,
                                                metadata=metadata, account_id=account, platform=args.platform)
                root = Path(args.title_root).resolve()
                raw = (json.dumps(manifest, sort_keys=True, ensure_ascii=False, indent=1) + "\n").encode()
                out = root / "release" / ("package-" + hashlib.sha256(raw).hexdigest() + ".json")
                _write_once(root, out.relative_to(root), raw, mode=0o600)
                print("Verified final package written under release/; owner publication authorization remains separate.")
            return 0
        doc = decide(args.title_root, args.film)
    except (Refused, OSError, ValueError, TypeError) as exc:
        print("STOP: " + str(exc))
        return 2
    print(f"release decision for {doc['film']['sha256'][:12]}: {doc['verdict']}")
    for gate in doc["gates"]:
        print(f"  {gate['status']:4} {gate['id']}")
        for item in gate["open"]:
            print("         - " + item)
    if doc["verdict"] == "PASS":
        read = doc.get("person_must_read") or []
        print(f"A person must read {len(read)} item(s) before relying on this PASS; a PASS is necessary and never sufficient:")
        for entry in read[:10]:
            print(f"  - {entry['kind']}: {entry['id']}" + (" (" + ", ".join(entry["files"][:3]) + ")" if entry["files"] else ""))
        if len(read) > 10:
            print(f"  ... and {len(read) - 10} more in person_must_read")
    wording = doc.get("wording_read_list") or {}
    print(f"Wording to be read: {wording.get('count')} string(s), by gate {wording.get('gates')}, "
          f"{len(wording.get('opened_required') or [])} file(s) to open, list sha256 {wording.get('sha256')} ({WORDING_READ}).")
    print("Website regions are not a social geofence; actual destination scope is checked separately.")
    print("A PASS is not publication consent or a worldwide legal guarantee.")
    return 0 if doc["verdict"] == "PASS" else 1
