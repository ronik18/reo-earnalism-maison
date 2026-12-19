"""Production media in the private R2 bucket, addressed by sha256; git keeps small manifests.

Owner decision, 12 Dec 2026 ("Yes, move all new media to R2"): a media file of a title (audio, video,
image, archive, array or weight file: MEDIA_EXT) is stored once in reo-earnalism-maison-private at

    media/sha256/<first 2 hex>/<sha256><ext>

and recorded in a `.media.json` manifest in its own directory (schema eav.media-manifest/1:
{"schema", "files": {name: {"sha256", "bytes", "key"}}}, sorted keys, no clock, so the same files give
the same bytes). Git tracks the manifests; `.gitignore` (the "eav media store" block) ignores the media.

    eav media-push  --root R [PATH ...] [--tracked]   upload (once per key, verified) and record
    eav media-pull  --root R [PATH ...]               restore what the manifests list, verified
    eav media-check --root R [PATH ...]               nonzero if a file is unrecorded or an object is missing

Which files: git decides. A media file is in scope when it is untracked and either not ignored, or ignored
by a rule inside the "eav media store" block of the repository's .gitignore (so the older derived-cache
rules above it, such as .downloads/, qc/faces/ or stills-trimmed/, keep those caches out of the store).
`--tracked` also takes git-tracked media (the owner's 12 Dec 2026 migration of the media already in git),
except READ_FROM_GIT (files code or tests open straight from the checkout). Hidden names (".x") are never
media. Nothing here deletes a local file, untracks a file or touches the index.

R2 goes through modal_requests (the Cloudflare v4 API client, its retries and its token rule: in the
session the egress proxy authenticates, in GitHub Actions the CLOUDFLARE_R2_TOKEN secret); no token is
read from disk or printed. A PUT is verified before it is recorded: by reading the object back and
comparing sha256 (the default), or, with `--verify etag`, by the MD5 etag R2 returns for a single-part
PUT (falling back to the read-back when the etag is not an MD5).

Large files: the Cloudflare REST path has no multipart and refuses a very large single PUT (a 420 MB file
was reset mid-transfer). A file larger than PART_THRESHOLD is therefore stored as several part objects of
PART_BYTES each (the last one shorter), at the whole file's key plus `.part-<n>-of-<total>` (four digits
each, so the parts sort), for example media/sha256/ab/<sha256>.mp4.part-0001-of-0003. Each part is verified
like a whole object. The manifest entry keeps the whole file's `sha256`, `bytes` and `key` and gains
`"parts": [{"sha256", "bytes"}, ...]` in order; an entry without `parts` is a single object, as before.
The whole object is not stored for a split file. Push streams one part at a time and skips a part already
listed with its size, so a failed push resumes; nothing is recorded until every part is stored. Pull
verifies each part as it arrives and the whole file's sha256 before renaming it into place.
"""
import fnmatch
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from . import modal_requests

SCHEMA = "eav.media-manifest/1"
MANIFEST = ".media.json"
KEY_PREFIX = "media/sha256/"
KEY_RE = re.compile(r"^media/sha256/([0-9a-f]{2})/([0-9a-f]{64})(\.[a-z0-9]+)?$")
SHA_RE = re.compile(r"^[0-9a-f]{64}$")
PART_KEY_RE = re.compile(r"^(media/sha256/[0-9a-f]{2}/[0-9a-f]{64}(?:\.[a-z0-9]+)?)\.part-(\d{4})-of-(\d{4})$")
# A file larger than PART_THRESHOLD is stored as parts of PART_BYTES (module attributes: tests change them).
PART_THRESHOLD = 256 * 2**20
PART_BYTES = 128 * 2**20
MAX_PARTS = 9999
# What the toolkit writes (wav mp3 flac m4a ogg; mp4 mov webm mkv; png jpg webp gif exr tif; zip tar;
# npy npz safetensors pt pth). JSON, text, notebooks and subtitles stay in git.
MEDIA_EXT = frozenset((".wav", ".mp3", ".flac", ".m4a", ".aac", ".ogg", ".opus",
                       ".mp4", ".mov", ".webm", ".mkv",
                       ".png", ".jpg", ".jpeg", ".webp", ".gif", ".exr", ".tif", ".tiff",
                       ".zip", ".tar", ".npy", ".npz", ".safetensors", ".pt", ".pth"))
BLOCK_BEGIN = "# eav media store: BEGIN"
BLOCK_END = "# eav media store: END"
# Files code or tests read straight from the git checkout (no manifest, no pull): never moved by
# --tracked. Listed in references/media-read-from-git.json (repository-relative fnmatch patterns).
READ_FROM_GIT_FILE = Path(__file__).resolve().parents[2] / "references" / "media-read-from-git.json"


def _read_from_git_list() -> tuple:
    data = json.loads(READ_FROM_GIT_FILE.read_text(encoding="utf-8"))
    return tuple(e["path"] for e in data["paths"])


READ_FROM_GIT = _read_from_git_list()


class MediaError(Exception):
    """A media-store step failed; nothing after it was recorded."""


# ---------------------------------------------------------------- keys, hashes, manifests
def is_media(path) -> bool:
    p = Path(path)
    return p.suffix.lower() in MEDIA_EXT and not p.name.startswith(".")


def key_for(sha256, suffix) -> str:
    if not SHA_RE.fullmatch(sha256 or ""):
        raise MediaError(f"not a sha256: {sha256!r}")
    return f"{KEY_PREFIX}{sha256[:2]}/{sha256}{suffix.lower()}"


def key_prefix(key) -> str:
    """media/sha256/ab/ of a key (the unit one list call covers)."""
    pm = PART_KEY_RE.fullmatch(key or "")
    m = KEY_RE.fullmatch(pm.group(1) if pm else key or "")
    if not m:
        raise MediaError(f"not a media key: {key!r}")
    return f"{KEY_PREFIX}{m.group(1)}/"


def part_key(key, index, total) -> str:
    """The object key of part index (1-based) of total for the whole file's key."""
    if not KEY_RE.fullmatch(key or "") or not 1 <= index <= total <= MAX_PARTS:
        raise MediaError(f"no part {index} of {total} for key {key!r}")
    return f"{key}.part-{index:04d}-of-{total:04d}"


def sha256_file(path):
    """(sha256 hex, bytes) of a file, read in 1 MiB chunks."""
    h, n = hashlib.sha256(), 0
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
            n += len(chunk)
    return h.hexdigest(), n


def read_manifest(folder) -> dict:
    """{name: {sha256, bytes, key[, parts]}} of folder/.media.json ({} when there is none)."""
    path = Path(folder) / MANIFEST
    if not path.is_file():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except ValueError as e:
        raise MediaError(f"{path}: not JSON ({e})") from None
    if not isinstance(data, dict) or data.get("schema") != SCHEMA or not isinstance(data.get("files"), dict):
        raise MediaError(f"{path}: not an {SCHEMA} manifest")
    for name, entry in data["files"].items():
        _check_entry(path, name, entry)
    return data["files"]


def _check_entry(path, name, entry):
    if not isinstance(name, str) or not name or "/" in name or "\\" in name or name in (".", "..") \
            or name.startswith("."):
        raise MediaError(f"{path}: unsafe file name {name!r}")
    if not isinstance(entry, dict) or not SHA_RE.fullmatch(str(entry.get("sha256"))) \
            or not isinstance(entry.get("bytes"), int) or isinstance(entry.get("bytes"), bool) \
            or entry["bytes"] < 0:
        raise MediaError(f"{path}: entry {name!r} needs sha256 and bytes")
    m = KEY_RE.fullmatch(str(entry.get("key")))
    if not m or m.group(2) != entry["sha256"]:
        raise MediaError(f"{path}: entry {name!r} has key {entry.get('key')!r}, not its sha256's")
    if "parts" in entry:
        parts = entry["parts"]
        if not isinstance(parts, list) or not parts or len(parts) > MAX_PARTS:
            raise MediaError(f"{path}: entry {name!r} has an empty or invalid parts list")
        for i, part in enumerate(parts, 1):
            if not isinstance(part, dict) or not SHA_RE.fullmatch(str(part.get("sha256"))) \
                    or not isinstance(part.get("bytes"), int) or isinstance(part.get("bytes"), bool) \
                    or part["bytes"] <= 0:
                raise MediaError(f"{path}: entry {name!r} part {i} needs sha256 and positive bytes")
        if sum(part["bytes"] for part in parts) != entry["bytes"]:
            raise MediaError(f"{path}: entry {name!r}: the parts' bytes do not add up to {entry['bytes']}")


def entry_parts(entry) -> list:
    """[(object key, sha256, bytes)] of a split entry's parts, in order ([] for a single object)."""
    parts = entry.get("parts") or []
    return [(part_key(entry["key"], i, len(parts)), p["sha256"], p["bytes"])
            for i, p in enumerate(parts, 1)]


def manifest_bytes(files) -> bytes:
    return (json.dumps({"schema": SCHEMA, "files": files}, indent=1, sort_keys=True) + "\n").encode()


def write_manifest(folder, files) -> Path:
    """Atomic write of folder/.media.json; unchanged content is not rewritten."""
    path = Path(folder) / MANIFEST
    body = manifest_bytes(files)
    if path.is_file() and path.read_bytes() == body:
        return path
    fd, tmp = tempfile.mkstemp(dir=folder, prefix=".media-", suffix=".tmp")
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(body)
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)
    return path


# ---------------------------------------------------------------- git decides the scope
def repo_root(start) -> Path:
    try:
        out = subprocess.run(["git", "rev-parse", "--show-toplevel"], cwd=start, capture_output=True,
                             check=True).stdout.decode().strip()
    except (OSError, subprocess.CalledProcessError) as e:
        raise MediaError(f"{start} is not inside a git checkout ({e})") from None
    return Path(out).resolve()


def _git_z(repo, *args, stdin=None) -> list:
    try:
        out = subprocess.run(["git", *args], cwd=repo, input=stdin, capture_output=True, check=True).stdout
    except subprocess.CalledProcessError as e:
        raise MediaError(f"git {' '.join(args[:2])} failed: {e.stderr.decode(errors='replace').strip()}") \
            from None
    return [x.decode("utf-8", "surrogateescape") for x in out.split(b"\0") if x]


def block_lines(repo):
    """(first, last) line numbers of the "eav media store" block of repo/.gitignore, or None."""
    path = Path(repo) / ".gitignore"
    if not path.is_file():
        return None
    begin = end = None
    for i, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if line.strip() == BLOCK_BEGIN:
            begin = i
        elif line.strip() == BLOCK_END and begin is not None:
            end = i
            break
    return (begin, end) if begin and end else None


def _rel_specs(repo, paths) -> list:
    specs = []
    for p in paths:
        p = Path(p).resolve()
        if p != repo and repo not in p.parents:
            raise MediaError(f"{p} is outside the checkout {repo}")
        specs.append(p.relative_to(repo).as_posix() if p != repo else ".")
    return specs


def read_from_git(rel) -> bool:
    return any(fnmatch.fnmatchcase(rel, pat) for pat in READ_FROM_GIT)


def candidates(repo, paths, tracked=False, exclude=()) -> list:
    """Repository-relative paths of the media files in scope under paths (see the module doc),
    sorted. tracked=True adds git-tracked media (never READ_FROM_GIT); exclude: path prefixes."""
    repo = Path(repo).resolve()
    specs = _rel_specs(repo, paths)
    found = set(r for r in _git_z(repo, "ls-files", "-z", "--others", "--exclude-standard", "--", *specs)
                if is_media(r))
    ignored = [r for r in _git_z(repo, "ls-files", "-z", "--others", "--ignored", "--exclude-standard",
                                 "--", *specs) if is_media(r)]
    block = block_lines(repo)
    if ignored and block:
        out = _git_z(repo, "check-ignore", "-v", "-z", "--stdin",
                     stdin=b"".join(r.encode("utf-8", "surrogateescape") + b"\0" for r in ignored))
        for i in range(0, len(out) - 3, 4):
            source, line, _pattern, rel = out[i:i + 4]
            if source == ".gitignore" and line.isdigit() and block[0] <= int(line) <= block[1]:
                found.add(rel)
    if tracked:
        found.update(r for r in _git_z(repo, "ls-files", "-z", "--", *specs)
                     if is_media(r) and not read_from_git(r))
    ex = [e.rstrip("/") for e in _rel_specs(repo, exclude)]
    return sorted(r for r in found
                  if not any(r == e or r.startswith(e + "/") for e in ex) and (repo / r).is_file())


# ---------------------------------------------------------------- R2
class Bucket:
    """The object listing of the media prefixes, one list call per media/sha256/<xx>/ (cached)."""

    def __init__(self, opener=None, token=None):
        self.opener = opener or modal_requests.default_opener()
        self.token = token if token is not None else (os.environ.get(modal_requests.TOKEN_ENV) or None)
        self._seen = {}

    def objects(self, prefix) -> dict:
        if prefix not in self._seen:
            self._seen[prefix] = {o["key"]: _size(o.get("size"))
                                  for o in modal_requests.list_objects(prefix, self.opener, self.token)}
        return self._seen[prefix]

    def size(self, key):
        """The stored size of key (None: no such object)."""
        objs = self.objects(key_prefix(key))
        return objs[key] if key in objs else None

    def has(self, key, size=None) -> bool:
        objs = self.objects(key_prefix(key))
        return key in objs and (size is None or objs[key] in (None, size))

    def put(self, key, body: bytes, sha256, verify="readback") -> str:
        """PUT, then verify (read back and compare sha256; or the MD5 etag). Returns how it verified."""
        result = modal_requests.put_object(key, body, self.opener, self.token) or {}
        how = None
        etag = str(result.get("etag") or "").strip('"').lower()
        if verify == "etag" and re.fullmatch(r"[0-9a-f]{32}", etag):
            if etag != hashlib.md5(body).hexdigest():
                raise MediaError(f"{key}: the stored etag {etag} is not the MD5 of the bytes sent")
            how = "etag"
        if how is None:
            back = self.get(key)
            if hashlib.sha256(back).hexdigest() != sha256:
                raise MediaError(f"{key}: the object does not read back with the same sha256")
            how = "readback"
        self.objects(key_prefix(key))[key] = len(body)
        return how

    def get(self, key) -> bytes:
        return modal_requests.get_object(key, self.opener, self.token)


def _size(v):
    try:
        return int(v)
    except (TypeError, ValueError):
        return None


# ---------------------------------------------------------------- push, pull, check
def _plan_parts(path):
    """(whole sha256, bytes, [{"sha256", "bytes"}, ...]) of a file, read one part at a time."""
    whole, total, parts = hashlib.sha256(), 0, []
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(PART_BYTES), b""):
            whole.update(chunk)
            total += len(chunk)
            parts.append({"bytes": len(chunk), "sha256": hashlib.sha256(chunk).hexdigest()})
    if len(parts) > MAX_PARTS:
        raise MediaError(f"{path}: {len(parts)} parts is more than {MAX_PARTS}; raise PART_BYTES")
    return whole.hexdigest(), total, parts


def _push_parts(path, bucket, verify):
    """Store a large file as part objects. Returns (manifest entry, parts uploaded, bytes uploaded).
    A part already listed with its size is not uploaded again; nothing is recorded here."""
    sha, total, parts = _plan_parts(path)
    record = {"bytes": total, "key": key_for(sha, path.suffix), "parts": parts, "sha256": sha}
    sent = sent_bytes = 0
    with open(path, "rb") as f:
        for key, part_sha, size in entry_parts(record):
            body = f.read(size)
            if bucket.has(key, size):
                del body
                continue
            if len(body) != size or hashlib.sha256(body).hexdigest() != part_sha:
                raise MediaError(f"{path} changed while it was being stored")
            bucket.put(key, body, part_sha, verify)
            sent += 1
            sent_bytes += size
            del body
    return record, sent, sent_bytes


def push(repo, rels, bucket, verify="readback", log=print) -> dict:
    """Upload each file (unless its key is already listed with its size) and record it in its
    directory's manifest; one manifest write per directory. Never deletes anything."""
    repo = Path(repo).resolve()
    stats = {"files": 0, "uploaded": 0, "present": 0, "bytes": 0, "uploaded_bytes": 0, "manifests": 0,
             "split_files": 0, "parts_uploaded": 0}
    by_dir = {}
    for rel in rels:
        by_dir.setdefault(str(Path(rel).parent), []).append(rel)
    for folder_rel in sorted(by_dir):
        folder = repo / folder_rel
        files = dict(read_manifest(folder))
        before = dict(files)
        for rel in by_dir[folder_rel]:
            p = repo / rel
            if p.stat().st_size > PART_THRESHOLD:
                record, sent, sent_bytes = _push_parts(p, bucket, verify)
                if sent:
                    stats["uploaded"] += 1
                    stats["uploaded_bytes"] += sent_bytes
                else:
                    stats["present"] += 1
                stats["split_files"] += 1
                stats["parts_uploaded"] += sent
                files[p.name] = record
                stats["files"] += 1
                stats["bytes"] += record["bytes"]
                continue
            body = p.read_bytes()
            sha = hashlib.sha256(body).hexdigest()
            key = key_for(sha, p.suffix)
            if bucket.has(key, len(body)):
                stats["present"] += 1
            else:
                bucket.put(key, body, sha, verify)
                stats["uploaded"] += 1
                stats["uploaded_bytes"] += len(body)
            files[p.name] = {"bytes": len(body), "key": key, "sha256": sha}
            stats["files"] += 1
            stats["bytes"] += len(body)
            del body
        if files != before or not (folder / MANIFEST).is_file():
            write_manifest(folder, files)
            stats["manifests"] += 1
        if log:
            log(f"  {folder_rel}: {len(by_dir[folder_rel])} file(s) recorded in {MANIFEST}")
    return stats


def manifests(repo, paths) -> list:
    """Every .media.json under paths (a path may be a manifest's own directory or any ancestor)."""
    out = []
    for p in paths:
        p = Path(p).resolve()
        if p.is_file():
            p = p.parent
        for d, dirs, names in os.walk(p):
            dirs[:] = sorted(x for x in dirs if x != ".git")
            if MANIFEST in names:
                out.append(Path(d) / MANIFEST)
    return sorted(out)


def _pull_parts(entry, man, name, tmp, bucket):
    """Fetch a split entry's parts in order into tmp, each verified, then the whole file."""
    whole = hashlib.sha256()
    with open(tmp, "wb") as out:
        for key, part_sha, size in entry_parts(entry):
            body = bucket.get(key)
            if len(body) != size or hashlib.sha256(body).hexdigest() != part_sha:
                raise MediaError(f"{key}: the part does not match {man} entry {name!r}")
            whole.update(body)
            out.write(body)
    if whole.hexdigest() != entry["sha256"] or tmp.stat().st_size != entry["bytes"]:
        raise MediaError(f"{entry['key']}: the parts do not add up to {man} entry {name!r}")


def pull(repo, paths, bucket, log=print) -> dict:
    """Restore every manifest entry missing locally or with another sha256 (verified, written to a
    hidden sibling and renamed into place); a local file whose sha256 matches is never rewritten."""
    stats = {"entries": 0, "restored": 0, "kept": 0, "bytes": 0}
    for man in manifests(repo, paths):
        folder = man.parent
        for name, entry in sorted(read_manifest(folder).items()):
            stats["entries"] += 1
            target = folder / name
            if target.is_file() and target.stat().st_size == entry["bytes"] \
                    and sha256_file(target)[0] == entry["sha256"]:
                stats["kept"] += 1
                continue
            tmp = folder / f".{name}.eav-part"
            try:
                if entry.get("parts"):
                    _pull_parts(entry, man, name, tmp, bucket)
                else:
                    body = bucket.get(entry["key"])
                    if len(body) != entry["bytes"] or hashlib.sha256(body).hexdigest() != entry["sha256"]:
                        raise MediaError(f"{entry['key']}: the object does not match {man} entry {name!r}")
                    tmp.write_bytes(body)
                    body = None
                os.replace(tmp, target)
            finally:
                if tmp.exists():
                    tmp.unlink()
            stats["restored"] += 1
            stats["bytes"] += entry["bytes"]
            if log:
                log(f"  restored {target.relative_to(Path(repo).resolve()) if repo else target}")
    return stats


def check(repo, paths, bucket, verify_sha=False) -> dict:
    """{"unrecorded": [rel], "changed": [rel], "missing": [key (manifest:name)]}: untracked media in scope
    with no manifest entry, entries whose local file differs (size; sha256 with verify_sha), and entries
    whose object is not listed in R2 (list calls only, nothing is downloaded). A split entry needs every
    part listed with its size (and, with verify_sha, read back with its sha256); the whole object is not
    expected."""
    repo = Path(repo).resolve()
    out = {"unrecorded": [], "changed": [], "missing": [], "entries": 0}
    cache = {}
    for rel in candidates(repo, paths):
        folder = (repo / rel).parent
        if folder not in cache:
            cache[folder] = read_manifest(folder)
        entry = cache[folder].get(Path(rel).name)
        if entry is None:
            out["unrecorded"].append(rel)
        elif (repo / rel).stat().st_size != entry["bytes"] \
                or (verify_sha and sha256_file(repo / rel)[0] != entry["sha256"]):
            out["changed"].append(rel)
    for man in manifests(repo, paths):
        for name, entry in sorted(read_manifest(man.parent).items()):
            out["entries"] += 1
            where = f"({man.parent.relative_to(repo).as_posix()}/{name})"
            if entry.get("parts"):
                for key, part_sha, size in entry_parts(entry):
                    if not bucket.has(key, size):
                        out["missing"].append(f"{key} {where}")
                    elif verify_sha and hashlib.sha256(bucket.get(key)).hexdigest() != part_sha:
                        out["missing"].append(f"{key} {where} (read back with another sha256)")
            elif not bucket.has(entry["key"], entry["bytes"]):
                out["missing"].append(f"{entry['key']} {where}")
    return out


# ---------------------------------------------------------------- Modal job inputs
def push_inputs(path, bucket, verify="readback") -> dict:
    """modal-request: the job's inputs.zip in the store; returns the request's inputs record
    {"key", "sha256", "bytes"} and records it in the job folder's manifest."""
    path = Path(path)
    body = path.read_bytes()
    sha = hashlib.sha256(body).hexdigest()
    key = key_for(sha, path.suffix)
    if not bucket.has(key, len(body)):
        bucket.put(key, body, sha, verify)
    record = {"bytes": len(body), "key": key, "sha256": sha}
    files = dict(read_manifest(path.parent))
    if files.get(path.name) != record:
        files[path.name] = record
        write_manifest(path.parent, files)
    return record


def check_inputs_record(inputs) -> dict:
    if not isinstance(inputs, dict):
        raise MediaError(f"the request's inputs record is not an object: {inputs!r}")
    m = KEY_RE.fullmatch(str(inputs.get("key")))
    if not m or m.group(2) != inputs.get("sha256") or not isinstance(inputs.get("bytes"), int) \
            or isinstance(inputs.get("bytes"), bool):
        raise MediaError(f"the request's inputs record is invalid: {inputs!r}")
    return inputs


def fetch_inputs(inputs, dest, bucket) -> str:
    """The workflow, before modal-run: put the recorded inputs.zip at dest, verified. Returns
    "kept" (dest already has that sha256) or "fetched"."""
    inputs = check_inputs_record(inputs)
    dest = Path(dest)
    if dest.is_file() and dest.stat().st_size == inputs["bytes"] and sha256_file(dest)[0] == inputs["sha256"]:
        return "kept"
    body = bucket.get(inputs["key"])
    if len(body) != inputs["bytes"] or hashlib.sha256(body).hexdigest() != inputs["sha256"]:
        raise MediaError(f"{inputs['key']} does not match the request's inputs record")
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.parent / f".{dest.name}.eav-part"
    tmp.write_bytes(body)
    os.replace(tmp, dest)
    return "fetched"


# ---------------------------------------------------------------- CLI
def _stop(msg, nxt, code=2):
    from .cli import Stop
    return Stop(msg, nxt, code)


def _paths(args):
    root = Path(args.root).resolve()
    if not root.is_dir():
        raise _stop(f"no title root {root}", "Pass --root <title root>")
    paths = [Path(p) if Path(p).is_absolute() else Path.cwd() / p for p in (args.paths or [])] or [root]
    for p in paths:
        if not p.exists():
            raise _stop(f"no such path {p}", "Pass files or folders under the title root")
    return root, [p.resolve() for p in paths]


def _mb(n) -> str:
    return f"{n / 1e6:.1f} MB"


def cmd_media_push(args):
    root, paths = _paths(args)
    try:
        repo = repo_root(root)
        rels = candidates(repo, paths, tracked=args.tracked, exclude=args.exclude or ())
        print(f"media-push: {len(rels)} media file(s) in scope under {', '.join(_rel_specs(repo, paths))}"
              + (" (tracked included)" if args.tracked else ""))
        t0 = time.time()
        stats = push(repo, rels, Bucket(), verify=args.verify)
    except (MediaError, modal_requests.R2Error, OSError) as e:
        raise _stop(f"media-push stopped: {e}", "Fix the cause and rerun; finished files are kept "
                    "in R2 and are not uploaded again")
    split = (f"; {stats['split_files']} file(s) stored in parts, {stats['parts_uploaded']} part(s) uploaded"
             if stats["split_files"] else "")
    print(f"media-push: {stats['files']} file(s), {_mb(stats['bytes'])}: {stats['uploaded']} uploaded "
          f"({_mb(stats['uploaded_bytes'])}), {stats['present']} already in R2; {stats['manifests']} "
          f"manifest(s) written{split}; {time.time() - t0:.0f} s. r2://{modal_requests.R2_BUCKET}/{KEY_PREFIX}")


def cmd_media_pull(args):
    root, paths = _paths(args)
    try:
        repo = repo_root(root)
        stats = pull(repo, paths, Bucket())
    except (MediaError, modal_requests.R2Error, OSError) as e:
        raise _stop(f"media-pull stopped: {e}", "Fix the cause and rerun; restored files are kept")
    print(f"media-pull: {stats['entries']} manifest entr(ies): {stats['restored']} restored "
          f"({_mb(stats['bytes'])}), {stats['kept']} already present")


def cmd_media_check(args):
    root, paths = _paths(args)
    try:
        repo = repo_root(root)
        res = check(repo, paths, Bucket(), verify_sha=args.sha)
    except (MediaError, modal_requests.R2Error, OSError) as e:
        raise _stop(f"media-check could not finish: {e}", "Fix the cause and rerun")
    for what, label in (("unrecorded", "not in a manifest (run media-push)"),
                        ("changed", "differs from its manifest entry (run media-push)"),
                        ("missing", "listed in a manifest but missing in R2")):
        for item in res[what]:
            print(f"  {label}: {item}")
    bad = len(res["unrecorded"]) + len(res["changed"]) + len(res["missing"])
    print(f"media-check: {res['entries']} manifest entr(ies) present in R2"
          if not res["missing"] else f"media-check: {len(res['missing'])} of {res['entries']} entr(ies) missing in R2")
    if bad:
        raise _stop(f"media-check: {bad} problem(s)", f"python3 -m eav.cli media-push --root {args.root}", code=1)
    print("media-check: ok")


def add_parsers(add):
    """The three commands on cli's parser (add = cli's add(name): --root and --ledger)."""
    s = add("media-push")
    s.add_argument("paths", nargs="*", help="files or folders (default: the whole title root)")
    s.add_argument("--tracked", action="store_true", help="also git-tracked media (the 12 Dec 2026 migration)")
    s.add_argument("--exclude", action="append", help="a path to leave out (repeatable)")
    s.add_argument("--verify", choices=("readback", "etag"), default="readback",
                   help="how a PUT is verified: read back and compare sha256 (default) or R2's MD5 etag")
    s = add("media-pull")
    s.add_argument("paths", nargs="*", help="files or folders (default: the whole title root)")
    s = add("media-check")
    s.add_argument("paths", nargs="*", help="files or folders (default: the whole title root)")
    s.add_argument("--sha", action="store_true", help="hash every recorded local file (default: sizes)")


COMMANDS = {"media-push": cmd_media_push, "media-pull": cmd_media_pull, "media-check": cmd_media_check}


if __name__ == "__main__":  # pragma: no cover
    sys.exit("use python3 -m eav.cli media-push|media-pull|media-check")
