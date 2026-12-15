"""The blind request for the pick judge (`choose`): relabelled candidates, sheets, rubric and context.

A reviewer sees only labels A, B, C..., the sheets (one PNG per label), the rubric and the shot's context. No gate
level, motion note, candidate key, file name or hash appears in `request.json`. The mapping label -> candidate key
(and the ineligible candidates) is in `labels.private.json`, and the per-label file hashes in `hashes.private.json`;
neither is referenced from the request. The request does carry `bindings_sha256`, an opaque digest over the label ->
file-hash map and the exact bytes of labels.private.json, inside `request_sha256`: a changed candidate file, label map or
private file changes the request, so old reviews are parked. `verify_request` re-hashes the files before an answer is applied.

ffmpeg is reached only through an injected `runner(cmd) -> None` (default: subprocess.run(check=True)) and the clip
length through an injected `probe(path) -> seconds` (default: ffprobe), so tests run with fakes. Imports nothing
from `cli` or `critique`."""
import hashlib
import json
import os
import random
import shutil
import subprocess
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageOps

from eav import choose_policy

REQUEST_SCHEMA = "eav.choose-request/1"
PRIVATE_SCHEMA = "eav.choose-private/1"
HASHES_SCHEMA = "eav.choose-hashes/1"
MAX_SIDE = 1600
LABELS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
STRIP_FRAMES = 12      # evenly spaced frames per segment
JOIN_SIDE = 3          # frames on each side of a join (6 per join)
JOIN_STEP = 0.08       # seconds between join frames
_END_GUARD = 0.1       # seconds kept clear of the end: a seek at or past the last frame writes nothing
_COLS = 6
_FRAME_W = 480         # extracted frame width before tiling

MEANINGS = {
    "composition": "composition and visual hierarchy: focal point, balance, readability at film size",
    "anatomy": "anatomy: eyes, hands, limbs; no duplicated, melting or fused objects",
    "period": "period and world accuracy: no modern objects, glows or stray text",
    "identity": "identity, age and costume continuity against the anchor and neighbouring shots",
    "motion": "motion naturalness: glide, no stutter or freeze, a clean join between segments",
    "story": "story fit: the picture carries what the narration says at that moment",
}


class StaleRequest(Exception):
    """A candidate file or the request itself changed after the request was written."""


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def _canonical(doc: dict) -> bytes:
    return json.dumps(doc, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode("utf-8")


def _request_sha256(doc: dict) -> str:
    return hashlib.sha256(_canonical({k: v for k, v in doc.items() if k != "request_sha256"})).hexdigest()


def _bindings_sha256(hashes_labels: dict, private_bytes: bytes) -> str:
    """The opaque digest that binds a request to what it shows: sha256 over the sorted label -> {path: file sha256}
    map plus the sha256 of labels.private.json exactly as written (so the key mapping and the ineligible list are
    covered too). It is a one-way hash of data a reviewer never sees, so it reveals no key, path or file hash."""
    return hashlib.sha256(_canonical({"files": hashes_labels,
                                      "private": hashlib.sha256(private_bytes).hexdigest()})).hexdigest()


def _atomic(p: Path, data: bytes) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=p.parent, prefix=f".{p.stem}-", suffix=".tmp")
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
        os.chmod(tmp, 0o644)
        os.replace(tmp, p)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)


def _dump(doc) -> bytes:
    return (json.dumps(doc, indent=2, sort_keys=True, ensure_ascii=False) + "\n").encode("utf-8")


def _default_runner(cmd: list) -> None:
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)


def _default_probe(path: Path) -> float:
    p = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of",
                        "default=noprint_wrappers=1:nokey=1", str(path)], capture_output=True, text=True)
    try:
        return float(p.stdout.strip())
    except ValueError:
        raise ValueError(f"cannot read the duration of {path.name}: {(p.stderr or 'ffprobe gave no duration').strip()[:200]}")


# ------------------------------------------------------------------------------------------------ labels
def _label_order(candidates: list) -> list:
    """Indexes of the eligible candidates in the deterministic shuffled order, seeded by the sha256 of the sorted
    sha256 values of every candidate file (so the same files always give the same labels)."""
    shas = sorted(h for c in candidates for h in c.sha256.values())
    seed = int(hashlib.sha256("\n".join(shas).encode("ascii")).hexdigest(), 16)
    # start from a canonical order (by the candidate's own hashes) so the input order cannot change the labels
    order = sorted((i for i, c in enumerate(candidates) if c.eligible),
                   key=lambda i: (sorted(candidates[i].sha256.values()), candidates[i].key))
    random.Random(seed).shuffle(order)
    return order


# ------------------------------------------------------------------------------------------------ sheets
def _still_sheet(cand, out: Path) -> None:
    with Image.open(cand.files[0]) as im:
        im = ImageOps.exif_transpose(im).convert("RGB")
        im.thumbnail((MAX_SIDE, MAX_SIDE), Image.LANCZOS)
        im.save(out, format="PNG")


def _frame_times(duration: float) -> list:
    last = max(duration - min(_END_GUARD, duration / 8), 0.0)
    return [last * i / (STRIP_FRAMES - 1) for i in range(STRIP_FRAMES)]


def _join_times(d_before: float, d_after: float) -> tuple:
    end = max(d_before - _END_GUARD, 0.0)
    before = [max(end - JOIN_STEP * k, 0.0) for k in range(JOIN_SIDE - 1, -1, -1)]
    after = [min(JOIN_STEP * k, max(d_after - _END_GUARD, 0.0)) for k in range(JOIN_SIDE)]
    return before, after


def _extract(runner, seg: Path, t: float, out: Path) -> Path:
    runner(["ffmpeg", "-v", "error", "-y", "-ss", f"{t:.3f}", "-i", str(seg), "-frames:v", "1",
            "-vf", f"scale={_FRAME_W}:-2", str(out)])
    if not out.is_file():
        raise ValueError(f"ffmpeg wrote no frame at {t:.3f}s of {seg.name}")
    return out


def _tile(rows: list, out: Path) -> None:
    """rows: [(heading, [png path])] -> one PNG, at most MAX_SIDE wide, headings drawn above each row."""
    first = Image.open(rows[0][1][0])
    cell_w = MAX_SIDE // _COLS
    cell_h = max(1, round(cell_w * first.size[1] / max(first.size[0], 1)))
    head = 14
    laid = []     # (heading, [(row index in grid, col, path)])
    grid_rows = 0
    for heading, paths in rows:
        laid.append((heading, grid_rows))
        grid_rows += -(-len(paths) // _COLS)
    height = grid_rows * cell_h + len(rows) * head
    sheet = Image.new("RGB", (cell_w * _COLS, height), (24, 24, 24))
    draw = ImageDraw.Draw(sheet)
    y = 0
    for heading, paths in rows:
        draw.text((2, y + 1), heading, fill=(235, 235, 235))
        y += head
        for i, path in enumerate(paths):
            with Image.open(path) as fr:
                fr = fr.convert("RGB").resize((cell_w, cell_h), Image.LANCZOS)
            sheet.paste(fr, ((i % _COLS) * cell_w, y + (i // _COLS) * cell_h))
        y += (-(-len(paths) // _COLS)) * cell_h
    sheet.save(out, format="PNG")


def _clip_sheet(cand, out: Path, runner, probe) -> None:
    durations = [float(probe(seg)) for seg in cand.files]
    work = Path(tempfile.mkdtemp(dir=out.parent, prefix=".frames-"))
    try:
        rows = []
        for si, (seg, dur) in enumerate(zip(cand.files, durations), 1):
            frames = [_extract(runner, seg, t, work / f"s{si}-{j:02d}.png")
                      for j, t in enumerate(_frame_times(dur))]
            rows.append((f"segment {si} of {len(cand.files)}", frames))
        for ji in range(len(cand.files) - 1):
            before, after = _join_times(durations[ji], durations[ji + 1])
            frames = [_extract(runner, cand.files[ji], t, work / f"j{ji}-a{k}.png") for k, t in enumerate(before)]
            frames += [_extract(runner, cand.files[ji + 1], t, work / f"j{ji}-b{k}.png") for k, t in enumerate(after)]
            rows.append((f"join {ji + 1} to {ji + 2}", frames))
        _tile(rows, out)
    finally:
        shutil.rmtree(work, ignore_errors=True)


# ------------------------------------------------------------------------------------------------ request
def write_request(scope_dir: Path, scope: str, kind: str, candidates: list, context: dict, policy: dict,
                  runner=None, probe=None) -> Path:
    """Write scope_dir/request.json (schema eav.choose-request/1) plus labels.private.json, hashes.private.json and
    sheets/<label>.png. Only eligible candidates are labelled; ineligible ones are listed in the private file.
    Raises ValueError when no candidate is eligible, more than 26 are, or a candidate's kind is not `kind`."""
    scope_dir = Path(scope_dir)
    weights = choose_policy.weights_for(policy, kind)      # also validates kind
    for c in candidates:
        if c.kind != kind:
            raise ValueError(f"candidate {c.key!r} is a {c.kind}, the request is for {kind}s")
    order = _label_order(candidates)
    if not order:
        raise ValueError("no eligible candidate: nothing to put in front of reviewers")
    if len(order) > len(LABELS):
        raise ValueError(f"{len(order)} eligible candidates; at most {len(LABELS)} can be labelled")
    _check_context(context, candidates)
    runner = runner or _default_runner
    probe = probe or _default_probe
    scope_dir.mkdir(parents=True, exist_ok=True)
    staging = Path(tempfile.mkdtemp(dir=scope_dir, prefix=".sheets-new-"))   # swapped in only after every sheet renders
    try:
        return _write_staged(scope_dir, staging, scope, kind, candidates, context, policy, weights, order,
                             runner, probe)
    finally:
        shutil.rmtree(staging, ignore_errors=True)


def _check_context(context, candidates) -> None:
    """The context is stored verbatim, so it must not name a candidate: key, file path or name, or sha256."""
    text = json.dumps(context, ensure_ascii=False)
    for c in candidates:
        needles = [c.key] + [str(p) for p in c.files] + [Path(p).name for p in c.files] + list(c.sha256.values())
        for n in needles:
            if n and not (n.isdigit() and len(n) <= 3 and n == c.key) and n in text:
                raise ValueError(f"context names a candidate ({n!r}): reviewers must stay blind; describe it "
                                 "without keys, file names, paths or hashes")


def _write_staged(scope_dir, staging, scope, kind, candidates, context, policy, weights, order, runner, probe):
    labels, sheets, label_key, hashes = [], {}, {}, {}
    for label, idx in zip(LABELS, order):
        cand = candidates[idx]
        out = staging / f"{label}.png"
        if kind == "still":
            _still_sheet(cand, out)
        else:
            _clip_sheet(cand, out, runner, probe)
        labels.append(label)
        sheets[label] = [f"sheets/{label}.png"]
        label_key[label] = cand.key
        hashes[label] = dict(cand.sha256)

    ineligible = [{"key": c.key, "level": c.level, "why": c.why} for c in candidates if not c.eligible]
    private = _dump({"schema": PRIVATE_SCHEMA, "scope": scope, "kind": kind, "labels": label_key,
                     "ineligible": ineligible})
    doc = {"schema": REQUEST_SCHEMA, "scope": scope, "kind": kind,
           "rubric": {dim: MEANINGS[dim] for dim in weights},
           "scale": list(policy["scale"]), "evidence_below": policy["evidence_below"],
           "labels": labels, "sheets": sheets, "context": context,
           "bindings_sha256": _bindings_sha256(hashes, private)}     # inside the hash: a changed file or key changes the request
    doc["request_sha256"] = _request_sha256(doc)
    # Everything is rendered; now swap. The old sheets are parked, restored if the swap fails, dropped otherwise.
    sheets_dir, parked = scope_dir / "sheets", scope_dir / ".sheets-old"
    shutil.rmtree(parked, ignore_errors=True)
    if sheets_dir.exists():
        os.replace(sheets_dir, parked)
    try:
        os.replace(staging, sheets_dir)
        _atomic(scope_dir / "labels.private.json", private)
        _atomic(scope_dir / "hashes.private.json", _dump({"schema": HASHES_SCHEMA, "labels": hashes}))
        path = scope_dir / "request.json"
        _atomic(path, _dump(doc))
    except BaseException:
        if parked.exists():
            shutil.rmtree(sheets_dir, ignore_errors=True)
            os.replace(parked, sheets_dir)
        raise
    shutil.rmtree(parked, ignore_errors=True)
    return path


def verify_request(scope_dir: Path, candidates: list) -> None:
    """Raise StaleRequest unless request.json is unchanged and every labelled candidate's files still hash to what
    was recorded (the files are re-hashed here, the candidates' own sha256 fields are not trusted)."""
    scope_dir = Path(scope_dir)

    def load(name):
        try:
            return json.loads((scope_dir / name).read_text("utf-8"))
        except (OSError, ValueError) as e:
            raise StaleRequest(f"{scope_dir / name} cannot be read ({type(e).__name__}); write the request again") from e

    request = load("request.json")
    if not isinstance(request, dict) or request.get("request_sha256") != _request_sha256(request):
        raise StaleRequest("request.json changed after it was written; write the request again")
    try:
        private_bytes = (scope_dir / "labels.private.json").read_bytes()
    except OSError as e:
        raise StaleRequest(f"{scope_dir / 'labels.private.json'} cannot be read ({type(e).__name__}); "
                           "write the request again") from e
    label_key = load("labels.private.json").get("labels")
    recorded = load("hashes.private.json").get("labels")
    if not isinstance(label_key, dict) or not isinstance(recorded, dict) or not label_key:
        raise StaleRequest("the private label files are unreadable; write the request again")
    # the private files are authoritative: the request's own label list must agree with them exactly
    if not (set(request.get("labels") or []) == set(label_key) == set(recorded)):
        raise StaleRequest("request.json and the private label files disagree on the labels; write the request again")
    if "bindings_sha256" not in request:     # a request written before the digest existed: it binds no file, so refuse it
        raise StaleRequest("request.json has no bindings_sha256 (written by an older version, so it does not bind "
                           "the candidate files); write the request again")
    if not isinstance(request.get("bindings_sha256"), str) or \
            request["bindings_sha256"] != _bindings_sha256(recorded, private_bytes):
        raise StaleRequest("the private label files changed after the request was written (the label-to-candidate "
                           "map, the ineligible list or the recorded file hashes); write the request again")
    by_key = {c.key: c for c in candidates}
    for label in sorted(label_key):
        cand = by_key.get(label_key.get(label))
        if cand is None:
            raise StaleRequest(f"label {label}: its candidate is no longer in the set; write the request again")
        want = recorded.get(label) or {}
        have_paths = sorted(str(p) for p in cand.files)
        if have_paths != sorted(want):
            raise StaleRequest(f"label {label}: the candidate's files changed; write the request again")
        for p in cand.files:
            try:
                now = _sha256_file(Path(p))
            except OSError as e:
                raise StaleRequest(f"label {label}: {Path(p).name} cannot be read ({type(e).__name__})") from e
            if now != want[str(p)]:
                raise StaleRequest(f"label {label}: {Path(p).name} changed since the request was written; "
                                   "write the request again")
