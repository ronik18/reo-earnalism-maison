"""benchrate: order seed, anonymiser, rating checks and per-arm summary for the model benchmark (package D3).

Spec: docs/media-studio/stack/benchmark-design.md sections 5, 6, 8 and fixtures/rubric.json. Offline: the only tools used
are ffmpeg and ffprobe on files the caller names. No network, no provider call, no spend. Standard library only.

Everything is deterministic: HMAC-SHA256 under a secret seed, never `random`. The seed file is never printed and never
written into a repository (the seed's own sha256 is the only trace). The key that maps review ids to candidates is
written outside the repository and is read only by `ratings-summary`.

ERRORS (exit 1): R1 sheet shape, R2 unknown review id or fixture, R3 checklist keys, R4 defect keys, R5 score keys,
R6 score values, R7 AI-blind arm on audio, R8 note or reason too long, R9 blinding break without a note,
R10 duplicate sheet, R11 pair does not match the packet.
PACKET (exit 1, both commands): P1 shape, stage name or seed hash; P2 a fixture id that is not in this set; P3 a review
id that is malformed or repeated, a fixture given twice, or a pair that is not two different takes of its fixture;
P4 development and held-out fixtures in one packet.
BINDING (exit 1, `ratings-summary`): B1 the key does not belong to the packet. A held-out packet is summarised only
when it is bound to the evidence it claims: B0 seal, plan or order not given; B2 the seal is invalid, unopened or does
not list a fixture; B3 the plan has errors, is not frozen, or the packet's stage is not its confirmation stage; B4 the
order file is for another stage, seed or fixture list; B5 a record in --dir is missing or is not the sealed record;
B6 a pair is rated without a take sheet for both sides in the same arm. An id that merely starts with HO- proves
nothing. The statistical helpers in benchplan stay usable on plain counts; that is arithmetic, not a finding.
GATES (exit 0): G1 a fixture record is not available (held-out id), so its checklist keys are not checked.
"""
import hashlib
import hmac
import json
import os
import re
import shutil
import subprocess
from pathlib import Path

from . import benchfixtures as bf
from . import benchplan
from .benchfixtures import ID_RE

KEY_SCHEMA = "eav.benchmark-key/1"
ORDER_SCHEMA = "eav.benchmark-order/1"
TAKES_SCHEMA = "eav.benchmark-takes/1"
PACKET_SCHEMA = "eav.benchmark-packet/1"
RATING_SCHEMA = "eav.benchmark-rating/1"
PAIR_SCHEMA = "eav.benchmark-pair/1"
TASKS = ("video", "video_edit", "image_edit", "audio")
ARMS = ("owner", "ai_blind")
ARM_LABEL = {"owner": "owner (one person's preference)",
             "ai_blind": "AI-blind (AI-assessed, from sampled frames; not human preference)"}
ARM_RATER = {"owner": "human", "ai_blind": "model-assisted"}
HEX64 = re.compile(r"^[0-9a-f]{64}$")
REVIEW_ID = re.compile(r"^r[0-9a-f]{12}$")
STAGE_RE = re.compile(r"^[A-Za-z0-9_.-]{1,40}$")
HEX64 = re.compile(r"^[0-9a-f]{64}$")
TAKE_KEYS = {"schema", "arm", "rater", "review_id", "checklist", "defects", "scores", "blinding_break"}
TAKE_OPT = {"break_note", "note"}
PAIR_KEYS = {"schema", "arm", "rater", "fixture_id", "left", "right", "choice"}
PAIR_OPT = {"reason"}
MAX_TEXT = 200
W, H, FPS = 1280, 720, 24
SHEET_N, STRIP_N = 12, 8
FF = ["ffmpeg", "-nostdin", "-hide_banner", "-loglevel", "error", "-y"]
BITEXACT = ["-fflags", "+bitexact", "-flags:v", "+bitexact", "-flags:a", "+bitexact"]
FIT = (f"scale={W}:{H}:force_original_aspect_ratio=decrease,pad={W}:{H}:(ow-iw)/2:(oh-ih)/2:black,setsar=1")


class RateError(Exception):
    """A refusal with one or more plain messages; nothing has been written."""

    def __init__(self, *messages):
        super().__init__("; ".join(messages))
        self.messages = list(messages)


# ---------------------------------------------------------------- small helpers

def _default_root() -> Path:
    return Path(__file__).resolve().parents[4]


def _inside(path, root) -> bool:
    p, r = Path(path).resolve(), Path(root).resolve()
    return p == r or r in p.parents


def _sha256_file(path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _load_json(path, what):
    try:
        doc = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        raise RateError(f"cannot read {what}: {e.__class__.__name__}")
    if not isinstance(doc, dict):
        raise RateError(f"{what} is not a JSON object")
    return doc


def _read_seed(path) -> bytes:
    try:
        text = Path(path).read_text(encoding="ascii").strip()
    except (OSError, ValueError) as e:
        raise RateError(f"cannot read the seed file: {e.__class__.__name__}")
    if not HEX64.match(text):
        raise RateError("the seed file does not hold 32 bytes as 64 lowercase hex characters")
    return bytes.fromhex(text)


def seed_sha256(seed: bytes) -> str:
    return hashlib.sha256(seed).hexdigest()


def mac(seed: bytes, msg: str) -> str:
    return hmac.new(seed, msg.encode("utf-8"), hashlib.sha256).hexdigest()


def _text_ok(x) -> bool:
    return isinstance(x, str) and len(x) <= MAX_TEXT


def _int(x, low=None, high=None):
    return (isinstance(x, int) and not isinstance(x, bool) and (low is None or x >= low)
            and (high is None or x <= high))


def _write_new(path, data: bytes, mode=0o644):
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, mode)
    with os.fdopen(fd, "wb") as f:
        f.write(data)


def _dump(doc) -> bytes:
    return (json.dumps(doc, sort_keys=True, indent=2, ensure_ascii=False) + "\n").encode("utf-8")


# ---------------------------------------------------------------- order seed and order

def make_seed(out, repo_root=None) -> str:
    out = Path(out)
    root = Path(repo_root) if repo_root else _default_root()
    if _inside(out, root):
        raise RateError("the seed file may not lie inside the repository")
    if out.exists() or out.is_symlink():
        raise RateError("the seed file already exists; it is never overwritten")
    if not out.parent.is_dir():
        raise RateError("the seed file's folder does not exist")
    seed = os.urandom(32)
    _write_new(out, (seed.hex() + "\n").encode("ascii"), 0o600)
    return seed_sha256(seed)


def make_order(seed: bytes, ids, stage) -> dict:
    if not isinstance(stage, str) or not STAGE_RE.match(stage):
        raise RateError("the stage name must be 1 to 40 letters, digits, dot, dash or underscore")
    ids = list(ids)
    if not ids:
        raise RateError("no fixture ids given")
    bad = [i for i in ids if not isinstance(i, str) or not ID_RE.match(i)]
    if bad:
        raise RateError(f"not a fixture id: {', '.join(str(b) for b in bad)}")
    if len(set(ids)) != len(ids):
        raise RateError("a fixture id is given twice")
    ranked = sorted(ids, key=lambda i: (mac(seed, f"order|{stage}|{i}"), i))
    left = {i: bool(int(mac(seed, f"side|{stage}|{i}")[-1], 16) & 1) for i in ranked}
    return {"schema": ORDER_SCHEMA, "stage": stage, "seed_sha256": seed_sha256(seed), "fixtures": ranked,
            "first_left": left}


# ---------------------------------------------------------------- ffmpeg

def _run(cmd, what):
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=600)
    except FileNotFoundError:
        raise RateError(f"{cmd[0]} is not installed")
    except subprocess.TimeoutExpired:
        raise RateError(f"{what} timed out")
    if r.returncode != 0:
        raise RateError(f"{what} failed (exit {r.returncode})")
    return r.stdout


def probe(path) -> dict:
    out = _run(["ffprobe", "-v", "error", "-show_format", "-show_streams", "-of", "json", str(path)], "ffprobe")
    try:
        return json.loads(out)
    except ValueError:
        raise RateError("ffprobe gave no readable answer")


def _duration(info):
    try:
        return round(float(info["format"]["duration"]), 3)
    except (KeyError, ValueError, TypeError):
        return None


def _count_frames(path) -> int:
    out = _run(["ffprobe", "-v", "error", "-count_frames", "-select_streams", "v:0", "-show_entries",
                "stream=nb_read_frames", "-of", "json", str(path)], "ffprobe")
    try:
        return int(json.loads(out)["streams"][0]["nb_read_frames"])
    except (KeyError, IndexError, ValueError, TypeError):
        raise RateError("cannot count the frames of a review copy")


def _video_copy(src, dst):
    _run(FF + ["-i", str(src), "-map", "0:v:0", "-vf", f"{FIT},fps={FPS},format=yuv420p", "-c:v", "libx264",
               "-crf", "18", "-preset", "fast", "-threads", "1", "-an", "-map_metadata", "-1",
               "-map_chapters", "-1", "-metadata:s:v", "handler_name=", "-movflags", "+faststart", *BITEXACT,
               str(dst)], "video review copy")


def _wav_copy(src, dst):
    _run(FF + ["-i", str(src), "-vn", "-map", "0:a:0", "-ac", "1", "-ar", "48000", "-c:a", "pcm_s16le",
               "-map_metadata", "-1", *BITEXACT, "-f", "wav", str(dst)], "audio review copy")


def _image_copy(src, dst):
    _run(FF + ["-i", str(src), "-frames:v", "1", "-vf", FIT, "-map_metadata", "-1", *BITEXACT, "-f", "image2",
               str(dst)], "image review copy")


def _frames_sheet(video, n_frames, dst):
    if n_frames < SHEET_N:
        raise RateError("a clip is shorter than 12 frames")
    idx = sorted({min(n_frames - 1, int((k + 0.5) * n_frames / SHEET_N)) for k in range(SHEET_N)})
    sel = "+".join(f"eq(n\\,{i})" for i in idx)
    _run(FF + ["-i", str(video), "-vf", f"select='{sel}',scale=640:360,tile=4x3", "-fps_mode", "passthrough",
               "-frames:v", "1", "-map_metadata", "-1", str(dst)], "contact sheet")


def _frames_strip(video, n_frames, dst):
    start = max(0, min(n_frames - STRIP_N, n_frames // 2 - STRIP_N // 2))
    _run(FF + ["-i", str(video), "-vf",
               f"select='between(n\\,{start}\\,{start + STRIP_N - 1})',scale=320:180,tile={STRIP_N}x1",
               "-fps_mode", "passthrough", "-frames:v", "1", "-map_metadata", "-1", str(dst)], "frame strip")


# ---------------------------------------------------------------- anonymise

def _validate_takes(takes, order):
    if takes.get("schema") != TAKES_SCHEMA:
        raise RateError(f"the takes file schema must be {TAKES_SCHEMA}")
    lst = takes.get("takes")
    if not isinstance(lst, list) or not lst:
        raise RateError("the takes file lists no takes")
    keys = {"fixture_id", "candidate", "take", "task", "path", "sha256"}
    seen = set()
    for t in lst:
        if not isinstance(t, dict) or set(t) != keys:
            raise RateError("a take must have exactly: " + ", ".join(sorted(keys)))
        if not (isinstance(t["fixture_id"], str) and isinstance(t["candidate"], str) and t["candidate"]
                and _int(t["take"], 1) and t["task"] in TASKS and isinstance(t["path"], str)
                and isinstance(t["sha256"], str) and HEX64.match(t["sha256"])):
            raise RateError("a take has a value of the wrong type or form")
        if t["fixture_id"] not in order["fixtures"]:
            raise RateError("a take names a fixture that is not in the order file")
        k = (t["fixture_id"], t["candidate"], t["take"])
        if k in seen:
            raise RateError("the same fixture, candidate and take is listed twice")
        seen.add(k)
    if takes.get("stage") != order.get("stage"):
        raise RateError("the takes file and the order file name different stages")


def anonymise(takes_path, seed_file, order_path, out_dir, key_out, repo_root=None) -> dict:
    root = Path(repo_root) if repo_root else _default_root()
    out_dir, key_out = Path(out_dir), Path(key_out)
    for p, what in ((out_dir, "the review folder"), (key_out, "the key file")):
        if _inside(p, root):
            raise RateError(f"{what} may not lie inside the repository")
    if key_out.exists() or key_out.is_symlink():
        raise RateError("the key file already exists; it is never overwritten")
    if not key_out.parent.is_dir():
        raise RateError("the key file's folder does not exist")
    if out_dir.exists() and (not out_dir.is_dir() or any(out_dir.iterdir())):
        raise RateError("the review folder must not exist yet, or be empty")
    seed = _read_seed(seed_file)
    order = _load_json(order_path, "the order file")
    if order.get("schema") != ORDER_SCHEMA or order.get("seed_sha256") != seed_sha256(seed):
        raise RateError("the order file is not for this seed")
    takes = _load_json(takes_path, "the takes file")
    _validate_takes(takes, order)
    base = Path(takes_path).resolve().parent
    entries = []
    for t in takes["takes"]:
        src = Path(t["path"])
        src = src if src.is_absolute() else base / src
        if not src.is_file():
            raise RateError("a take's file is missing")
        if _sha256_file(src) != t["sha256"]:
            raise RateError("a take's file does not match its sha256; nothing was written")
        rid = "r" + mac(seed, f"take|{t['fixture_id']}|{t['candidate']}|{t['take']}")[:12]
        entries.append((rid, t, src))
    if len({e[0] for e in entries}) != len(entries):
        raise RateError("two takes share a review id; nothing was written")
    created_dir = not out_dir.exists()
    out_dir.mkdir(parents=True, exist_ok=True)
    try:
        key, per_fixture = {}, {}
        for rid, t, src in entries:
            info = probe(src)
            has_audio = any(s.get("codec_type") == "audio" for s in info.get("streams", []))
            task, files = t["task"], []
            if task == "audio":
                if not has_audio:
                    raise RateError("an audio take has no audio stream")
                main = out_dir / f"{rid}.wav"
                _wav_copy(src, main)
                files, width, height, dur = [main.name], None, None, _duration(info)
            elif task == "image_edit":
                main = out_dir / f"{rid}.png"
                _image_copy(src, main)
                files, width, height, dur = [main.name], W, H, None
            else:
                if not any(s.get("codec_type") == "video" for s in info.get("streams", [])):
                    raise RateError("a video take has no video stream")
                main = out_dir / f"{rid}.mp4"
                _video_copy(src, main)
                files = [main.name]
                if has_audio:
                    _wav_copy(src, out_dir / f"{rid}.wav")
                    files.append(f"{rid}.wav")
                n = _count_frames(main)
                _frames_sheet(main, n, out_dir / f"{rid}-sheet.png")
                _frames_strip(main, n, out_dir / f"{rid}-strip.png")
                files += [f"{rid}-sheet.png", f"{rid}-strip.png"]
                width, height, dur = W, H, _duration(info)
            key[rid] = {"fixture_id": t["fixture_id"], "candidate": t["candidate"], "take": t["take"],
                        "original_sha256": t["sha256"], "review_sha256": _sha256_file(main)}
            per_fixture.setdefault(t["fixture_id"], []).append(
                (rid, t, {"review_id": rid, "task": task, "files": files, "duration_s": dur, "width": width,
                          "height": height}))
        fixtures = []
        for fid in order["fixtures"]:
            rows = per_fixture.get(fid)
            if not rows:
                continue
            rows.sort(key=lambda r: r[0])
            fx = {"fixture_id": fid, "items": [r[2] for r in rows]}
            first = {}
            for rid, t, _ in rows:
                if t["take"] == 1:
                    first.setdefault(t["candidate"], rid)
            if len(first) == 2:
                (ca, ra), (cb, rb) = sorted(first.items())
                fx["pair"] = ({"left": ra, "right": rb} if order["first_left"].get(fid) else
                              {"left": rb, "right": ra})
            fixtures.append(fx)
        packet = {"schema": PACKET_SCHEMA, "stage": order["stage"], "seed_sha256": order["seed_sha256"],
                  "fixtures": fixtures}
        _write_new(out_dir / "packet.json", _dump(packet))
        _write_new(key_out, _dump({"schema": KEY_SCHEMA, "stage": order["stage"],
                                   "seed_sha256": order["seed_sha256"], "entries": key}), 0o600)
    except BaseException:
        if created_dir:
            shutil.rmtree(out_dir, ignore_errors=True)
        else:
            for f in out_dir.iterdir():
                f.unlink()
        raise
    return {"takes": len(entries), "fixtures": len(fixtures),
            "pairs": sum(1 for f in fixtures if "pair" in f)}


# ---------------------------------------------------------------- rating checks

def _short(x) -> str:
    return repr(x)[:40]


def _packet_index(packet, setdoc):
    """Shape and identity of the packet (P1 to P4). Returns (items, pairs, fixture_of, role)."""
    if (not isinstance(packet, dict) or packet.get("schema") != PACKET_SCHEMA
            or not isinstance(packet.get("fixtures"), list)):
        raise RateError(f"P1: the packet schema must be {PACKET_SCHEMA}")
    try:
        held_ids = set(bf.expected_held_out_ids(setdoc))
    except (KeyError, TypeError, AttributeError):
        raise RateError("the set manifest is malformed")
    errs = []
    if not (isinstance(packet.get("stage"), str) and STAGE_RE.match(packet["stage"])):
        errs.append("P1: the packet has no valid stage name")
    if not (isinstance(packet.get("seed_sha256"), str) and HEX64.match(packet["seed_sha256"])):
        errs.append("P1: the packet's seed_sha256 is not 64 lowercase hex digits")
    if not packet["fixtures"]:
        errs.append("P1: the packet has no fixtures")
    items, pairs, fixture_of, roles, fids = {}, {}, {}, set(), set()
    for fx in packet["fixtures"]:
        try:
            fid, its = fx["fixture_id"], fx["items"]
            parsed = bf.parse_id(fid)
            if parsed is None or (parsed[0] == "held_out" and fid not in held_ids):
                errs.append(f"P2: not a fixture of this set: {_short(fid)}")
                continue
            if fid in fids:
                errs.append(f"P3: fixture given twice: {fid}")
                continue
            fids.add(fid)
            roles.add(parsed[0])
            if not isinstance(its, list) or not its:
                raise TypeError
            own = set()
            for it in its:
                rid, task = it["review_id"], it["task"]
                if not (isinstance(rid, str) and REVIEW_ID.match(rid)):
                    errs.append(f"P3: {fid}: not a review id: {_short(rid)}")
                    continue
                if rid in items:
                    errs.append(f"P3: {fid}: review id appears twice in the packet: {rid}")
                    continue
                if task not in TASKS:
                    errs.append(f"P1: {fid}: unknown task for {rid}")
                    continue
                items[rid], fixture_of[rid] = task, fid
                own.add(rid)
            if "pair" in fx:
                left, right = fx["pair"]["left"], fx["pair"]["right"]
                if not (isinstance(left, str) and isinstance(right, str)) or left == right or not {left, right} <= own:
                    errs.append(f"P3: {fid}: the pair is not two different takes of this fixture")
                else:
                    pairs[fid] = (left, right)
        except (KeyError, TypeError):
            raise RateError("P1: the packet is malformed")
    if len(roles) > 1:
        errs.append("P4: the packet mixes development and held-out fixtures")
    if errs:
        raise RateError(*errs)
    return items, pairs, fixture_of, roles.pop()


def _dimensions(rubric):
    try:
        dims = [(d["id"], d["applies"], list(d["tasks"])) for d in rubric["dimensions"]]
        defects = {k: list(v) for k, v in rubric["defects_by_task"].items()}
        acc = rubric["acceptance"]
        _ = (rubric["checklist_answers"], rubric["defect_answers"], rubric["pair_choices"])
    except (KeyError, TypeError, AttributeError):
        raise RateError("the rubric is malformed")
    return dims, defects, acc


def _record(dir_, fid):
    p = Path(dir_) / f"{fid}.json"
    if not p.is_file():
        return None
    try:
        rec = json.loads(p.read_text(encoding="utf-8"))
        return rec if isinstance(rec, dict) else None
    except (OSError, ValueError):
        return None


def _keyset_msg(have, want, what):
    miss, extra = sorted(set(want) - set(have)), sorted(set(have) - set(want))
    parts = []
    if miss:
        parts.append("missing " + ", ".join(miss))
    if extra:
        parts.append("unexpected " + ", ".join(extra))
    return f"{what}: " + "; ".join(parts) if parts else None


def check_ratings(packet, rubric, setdoc, dir_, ratings_dir) -> dict:
    """Validate every *.json sheet. Returns {errors, gates, take_sheets, pair_sheets, valid_takes, valid_pairs}."""
    items, pairs, fixture_of, role = _packet_index(packet, setdoc)
    dims, defects_by_task, _ = _dimensions(rubric)
    defect_ids = set(setdoc.get("defect_ids", [])) if isinstance(setdoc, dict) else set()
    errors, gates, take_sheets, pair_sheets = [], [], [], []
    seen_take, seen_pair, no_record = set(), set(), set()
    folder = Path(ratings_dir)
    if not folder.is_dir():
        raise RateError("the ratings folder does not exist")
    files = sorted(folder.glob("*.json"))
    recs = {}

    def rec_for(fid):
        if fid not in recs:
            recs[fid] = _record(dir_, fid)
            if recs[fid] is None and fid not in no_record:
                no_record.add(fid)
                gates.append(f"G1 record not available: checklist keys not checked ({fid}); reference and speech "
                             "scores not checked")
        return recs[fid]

    for f in files:
        name = f.name
        try:
            s = json.loads(f.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            errors.append(f"R1: {name}: not readable JSON")
            continue
        if not isinstance(s, dict):
            errors.append(f"R1: {name}: not a JSON object")
            continue
        schema = s.get("schema")
        if schema not in (RATING_SCHEMA, PAIR_SCHEMA):
            errors.append(f"R1: {name}: unknown schema")
            continue
        take = schema == RATING_SCHEMA
        need, opt = (TAKE_KEYS, TAKE_OPT) if take else (PAIR_KEYS, PAIR_OPT)
        miss, extra = need - set(s), set(s) - need - opt
        if miss or extra:
            errors.append(f"R1: {name}: " + "; ".join(
                ([f"missing {', '.join(sorted(miss))}"] if miss else [])
                + ([f"unexpected {', '.join(sorted(str(e) for e in extra))}"] if extra else [])))
            continue
        arm, rater = s["arm"], s["rater"]
        if arm not in ARMS or not isinstance(rater, str) or not rater.strip():
            errors.append(f"R1: {name}: arm must be owner or ai_blind and rater a non-empty name")
            continue
        for fld in ("note", "break_note", "reason"):
            v = s.get(fld)
            if v is not None and not _text_ok(v):
                errors.append(f"R8: {name}: {fld} is not text of at most {MAX_TEXT} characters")
        if take:
            _check_take(s, name, arm, rater, items, fixture_of, rec_for, dims, defects_by_task, defect_ids,
                        seen_take, errors, take_sheets)
        else:
            _check_pair(s, name, arm, rater, pairs, seen_pair, errors, pair_sheets)
    return {"errors": errors, "gates": gates, "take_sheets": take_sheets, "pair_sheets": pair_sheets,
            "files": len(files), "pair_ids": pairs, "role": role, "stage": packet["stage"],
            "seed_sha256": packet["seed_sha256"], "fixture_of": fixture_of,
            "fixture_ids": sorted(set(fixture_of.values()))}


def _check_take(s, name, arm, rater, items, fixture_of, rec_for, dims, defects_by_task, defect_ids, seen, errors,
                out):
    n0 = len(errors)
    rid = s["review_id"]
    if not isinstance(rid, str) or rid not in items:
        errors.append(f"R2: {name}: unknown review id")
        return
    task, fid = items[rid], fixture_of[rid]
    if not isinstance(s["blinding_break"], bool):
        errors.append(f"R1: {name}: blinding_break must be true or false")
    elif s["blinding_break"] and not (isinstance(s.get("break_note"), str) and s["break_note"].strip()):
        errors.append(f"R9: {name}: blinding_break is true but break_note is empty")
    if arm == "ai_blind" and task == "audio":
        errors.append(f"R7: {name}: the AI-blind arm may not rate an audio take")
    k = (arm, rater, rid)
    if k in seen:
        errors.append(f"R10: {name}: a second sheet for the same arm, rater and review id")
        return
    seen.add(k)
    rec = rec_for(fid)
    for field, ans in (("checklist", ("yes", "no", "unclear")), ("defects", ("present", "absent", "unclear"))):
        if not isinstance(s[field], dict):
            errors.append(f"R1: {name}: {field} must be an object")
            return
    if rec is not None:
        want = [c.get("id") for c in rec.get("checklist", []) if isinstance(c, dict)]
        m = _keyset_msg(s["checklist"], want, "checklist keys")
        if m:
            errors.append(f"R3: {name}: {m}")
    for kk, v in s["checklist"].items():
        if v not in ("yes", "no", "unclear"):
            errors.append(f"R3: {name}: checklist {kk}: answer must be yes, no or unclear")
    m = _keyset_msg(s["defects"], defects_by_task.get(task, []), "defect keys")
    if m:
        errors.append(f"R4: {name}: {m}")
    for kk, v in s["defects"].items():
        if v not in ("present", "absent", "unclear"):
            errors.append(f"R4: {name}: defect {kk}: answer must be present, absent or unclear")
    if not isinstance(s["scores"], dict):
        errors.append(f"R1: {name}: scores must be an object")
        return
    mine = [(d, a) for d, a, ts in dims if task in ts]
    m = _keyset_msg(s["scores"], [d for d, _ in mine], "score keys")
    if m:
        errors.append(f"R5: {name}: {m}")
    for d, a in mine:
        if d not in s["scores"]:
            continue
        v = s["scores"][d]
        num, na = _int(v, 1, 5), v == "na"
        if a == "always":
            ok, want_ = num, "1 to 5"
        elif a == "character":
            ok, want_ = num or na, "1 to 5 or na"
        elif a == "reference" and rec is not None:
            has = bool(rec.get("reference") or rec.get("reference_video"))
            ok, want_ = (num, "1 to 5") if has else (na, "na")
        elif a == "speech" and rec is not None:
            sp = isinstance(rec.get("audio"), dict) and rec["audio"].get("kind") == "narration"
            ok, want_ = (num, "1 to 5") if sp else (na, "na")
        else:
            ok, want_ = num or na, "1 to 5 or na"
        if not ok:
            errors.append(f"R6: {name}: score {d} must be {want_}")
    if len(errors) == n0:
        out.append({"arm": arm, "rater": rater, "review_id": rid, "task": task, "checklist": s["checklist"],
                    "defects": s["defects"], "scores": s["scores"]})


def _check_pair(s, name, arm, rater, pairs, seen, errors, out):
    fid = s["fixture_id"]
    if not isinstance(fid, str) or fid not in pairs:
        errors.append(f"R2: {name}: unknown fixture id, or the fixture has no pair in the packet")
        return
    n0 = len(errors)
    if (s["left"], s["right"]) != pairs[fid]:
        errors.append(f"R11: {name}: left and right do not match the packet's pair")
    if s["choice"] not in ("left", "right", "none"):
        errors.append(f"R11: {name}: choice must be left, right or none")
    k = (arm, rater, fid)
    if k in seen:
        errors.append(f"R10: {name}: a second pair sheet for the same arm, rater and fixture")
        return
    seen.add(k)
    if len(errors) == n0:
        out.append({"arm": arm, "rater": rater, "fixture_id": fid, "choice": s["choice"]})


def render_check(r) -> str:
    L = [f"sheets read: {r['files']} (take sheets {len(r['take_sheets'])}, pair sheets {len(r['pair_sheets'])} valid)"]
    L += [f"ERROR {e}" for e in r["errors"]]
    L += [f"GATE {g}" for g in r["gates"]]
    return "\n".join(L)


# ---------------------------------------------------------------- summary

def _majority(n_yes, n) -> bool:
    return 2 * n_yes > n


def _sheet_accepted(sh, acc) -> bool:
    branch = acc["audio"] if sh["task"] == "audio" else acc["visual"]
    if branch.get("no_defect_present") and any(v == "present" for v in sh["defects"].values()):
        return False
    for d, lo in branch["min_scores"].items():
        v = sh["scores"].get(d)
        if not _int(v) or v < lo:
            return False
    return True


def _sheet_mean(sh):
    nums = [v for v in sh["scores"].values() if _int(v)]
    return sum(nums) / len(nums) if nums else None


def _check_key(check, key):
    """B1: the key must be the one written with this packet."""
    if not isinstance(key, dict) or key.get("schema") != KEY_SCHEMA or not isinstance(key.get("entries"), dict):
        raise RateError("B1: the key file is malformed")
    if key.get("stage") != check["stage"] or key.get("seed_sha256") != check["seed_sha256"]:
        raise RateError("B1: the key does not belong to this packet (stage or seed differs)")
    for rid, fid in check["fixture_of"].items():
        e = key["entries"].get(rid)
        if (not isinstance(e, dict) or e.get("fixture_id") != fid or not isinstance(e.get("candidate"), str)
                or not e["candidate"] or not isinstance(e.get("take"), int) or isinstance(e.get("take"), bool)):
            raise RateError("B1: the key does not match the packet's review ids")
    return key["entries"]


def bind_held_out(check, setdoc, dir_, *, seal, plan, order) -> dict:
    """B2 to B5: tie a held-out packet to the opened seal, the frozen plan's confirmation stage, the order file and the
    sealed records. Raises RateError; returns the binding that `summarise` requires for a held-out packet."""
    if check.get("role") != "held_out":
        raise RateError("B0: this packet is not a held-out packet")
    errs = []
    entries = {}
    if not isinstance(seal, dict):
        errs.append("B2: the seal file is malformed")
    else:
        serr = []
        good = bf._check_seal(seal, setdoc, serr)
        errs += ["B2: " + m for m in serr]
        if not (isinstance(seal.get("opened_at"), str) and bf.SEAL_TIME.match(seal["opened_at"])
                and bf._str(seal.get("opened_record"))):
            errs.append("B2: the seal records no opening (opened_at and opened_record): held-out ratings are not "
                        "summarised before the recorded start of the confirmation stage")
        entries = {e["id"]: e for e in good}
    for fid in check["fixture_ids"]:
        e = entries.get(fid)
        if e is None:
            if isinstance(seal, dict):
                errs.append(f"B2: {fid} is not in the seal")
            continue
        f = Path(dir_) / f"{fid}.json"
        try:
            ok = f.is_file() and bf.sha256_hex(f.read_bytes()) == e.get("sha256")
        except OSError:
            ok = False
        if not ok:
            errs.append(f"B5: {fid}: the record in --dir is missing or is not the sealed record")
    if not isinstance(plan, dict):
        errs.append("B3: the plan file is malformed")
    else:
        try:
            perr = benchplan.check(plan)["errors"]
        except (KeyError, TypeError, AttributeError, ValueError):
            perr = ["malformed"]
        stages = plan.get("stages") if isinstance(plan.get("stages"), list) else []
        mine = [st for st in stages if isinstance(st, dict) and st.get("id") == check["stage"]]
        if perr:
            errs.append(f"B3: the plan has {len(perr)} error(s); run bench-plan check")
        elif plan.get("status") != "frozen":
            errs.append("B3: the plan is not frozen")
        if len(mine) != 1 or mine[0].get("purpose") != "confirmation":
            errs.append("B3: the packet's stage is not the plan's confirmation stage")
    of = order.get("fixtures") if isinstance(order, dict) else None
    if (not isinstance(order, dict) or order.get("schema") != ORDER_SCHEMA or not isinstance(of, list)
            or not all(isinstance(i, str) for i in of)):
        errs.append("B4: the order file is malformed")
    elif (order.get("stage") != check["stage"] or order.get("seed_sha256") != check["seed_sha256"]
          or sorted(of) != check["fixture_ids"]):
        errs.append("B4: the order file does not belong to this packet (stage, seed or fixtures differ)")
    if errs:
        raise RateError(*errs)
    return {"held_out": True, "stage": check["stage"], "seed_sha256": check["seed_sha256"],
            "fixture_ids": list(check["fixture_ids"]), "seal_root_sha256": seal["root_sha256"],
            "opened_at": seal["opened_at"], "opened_record": seal["opened_record"]}


def summarise(check, key, rubric, binding=None) -> dict:
    """Per arm, never pooled. Outcomes are derived from the valid sheets only. A held-out packet needs the binding
    from `bind_held_out`; without it nothing is summarised."""
    _, _, acc = _dimensions(rubric)
    entries = _check_key(check, key)
    held = check["role"] == "held_out"
    if held and not (isinstance(binding, dict) and binding.get("held_out") is True
                     and binding.get("stage") == check["stage"]
                     and binding.get("seed_sha256") == check["seed_sha256"]
                     and binding.get("fixture_ids") == check["fixture_ids"]):
        raise RateError("B0: a held-out packet is summarised only with the opened seal, the frozen plan and the "
                        "order file (--seal, --plan, --order)")
    out = {}
    for arm in ARMS:
        takes_by = {}
        for sh in check["take_sheets"]:
            if sh["arm"] == arm:
                takes_by.setdefault(sh["review_id"], []).append(sh)
        pairs_by = {}
        for sh in check["pair_sheets"]:
            if sh["arm"] == arm:
                pairs_by.setdefault(sh["fixture_id"], []).append(sh["choice"])
        if not takes_by and not pairs_by:
            continue
        if held:
            for fid in sorted(pairs_by):
                if not all(r in takes_by for r in check["pair_ids"][fid]):
                    raise RateError(f"B6: {arm}: the pair on {fid} has no take sheet for both sides; a preference "
                                    "is not counted without the checklist and defect check of each take")
        cands = {}
        rerolls = 0
        for rid, shs in sorted(takes_by.items()):
            if entries[rid].get("take") != 1:
                # the design: take 1 decides acceptance and preference; a re-roll counts for cost only
                rerolls += 1
                continue
            n = len(shs)
            accepted = _majority(sum(_sheet_accepted(x, acc) for x in shs), n)
            ids = {d for x in shs for d in x["defects"]}
            crit = any(_majority(sum(x["defects"].get(d) == "present" for x in shs), n) for d in ids)
            means = [m for m in (_sheet_mean(x) for x in shs) if m is not None]
            c = cands.setdefault(entries[rid]["candidate"], {"rated": 0, "accepted": 0, "critical": 0, "means": []})
            c["rated"] += 1
            c["accepted"] += int(accepted)
            c["critical"] += int(crit)
            if means:
                c["means"].append(sum(means) / len(means))
        cand_rows = {}
        for name, c in sorted(cands.items()):
            lo, hi = benchplan.wilson(c["accepted"], c["rated"], benchplan.Z90)
            cand_rows[name] = {"takes_rated": c["rated"], "accepted": c["accepted"],
                               "acceptance_rate": c["accepted"] / c["rated"], "wilson90": [lo, hi],
                               "takes_with_critical_defect": c["critical"],
                               "mean_score": (sum(c["means"]) / len(c["means"])) if c["means"] else None}
        by_pair = {}
        for fid, choices in sorted(pairs_by.items()):
            left_rid, right_rid = check["pair_ids"][fid]
            cl, cr = entries[left_rid]["candidate"], entries[right_rid]["candidate"]
            n = len(choices)
            nl, nr = choices.count("left"), choices.count("right")
            outcome = cl if _majority(nl, n) else cr if _majority(nr, n) else None
            a, b = sorted((cl, cr))
            g = by_pair.setdefault((a, b), {"wins": {a: 0, b: 0}, "ties": 0, "ids": []})
            g["ids"].append(fid)
            if outcome is None:
                g["ties"] += 1
            else:
                g["wins"][outcome] += 1
        pair_rows = []
        for (a, b), g in sorted(by_pair.items()):
            v = benchplan.verdict(g["wins"][a], g["wins"][b], g["ties"], held_out=held, rater=ARM_RATER[arm])
            pair_rows.append({"a": a, "b": b, "wins_a": g["wins"][a], "wins_b": g["wins"][b], "ties": g["ties"],
                              "fixtures": len(g["ids"]), "held_out": held, "verdict": v})
        out[arm] = {"label": ARM_LABEL[arm], "candidates": cand_rows, "pairs": pair_rows,
                    "rerolls_rated_not_counted": rerolls}
    # across arms, still not pooled: the plan's own rule that an arm pointing the other way blocks a clear result
    cross = []
    if "owner" in out and "ai_blind" in out:
        for po in out["owner"]["pairs"]:
            for pa in out["ai_blind"]["pairs"]:
                if (po["a"], po["b"]) == (pa["a"], pa["b"]) and po["held_out"] and pa["held_out"]:
                    c = benchplan.combine(po["verdict"], pa["verdict"])
                    cross.append({"a": po["a"], "b": po["b"], "verdict": c["verdict"], "reason": c["reason"]})
    return {"arms": out, "across_arms": cross, "role": check["role"],
            "binding": ({k: binding[k] for k in ("stage", "seal_root_sha256", "opened_at", "opened_record")}
                        if held else None)}


def render_summary(s) -> str:
    L = []
    if s.get("binding"):
        b = s["binding"]
        L += ["", f"held-out confirmation: stage {b['stage']}; seal root {b['seal_root_sha256']}; opened "
                  f"{b['opened_at']} ({b['opened_record']})"]
    for arm in ARMS:
        a = s["arms"].get(arm)
        if not a:
            continue
        L += ["", f"== {a['label']} =="]
        if arm == "ai_blind":
            L.append("Q4, Q5 and CD-07 are judged from sampled frames, not playback; audio is not rated.")
        L.append("Per candidate (descriptive, not tested; Wilson 90% interval; no ranking):")
        for name, r in a["candidates"].items():
            ms = "no scores" if r["mean_score"] is None else f"{r['mean_score']:.2f}"
            L.append(f"  {name}: takes rated {r['takes_rated']}; first-pass accepted {r['accepted']} "
                     f"(rate {r['acceptance_rate']:.2f}, Wilson90 {r['wilson90'][0]:.2f} to {r['wilson90'][1]:.2f}) "
                     f"- not tested; takes with a critical defect {r['takes_with_critical_defect']} - not tested; "
                     f"mean score {ms} - not tested")
        if not a["candidates"]:
            L.append("  no take sheets in this arm")
        if a.get("rerolls_rated_not_counted"):
            L.append(f"  re-rolls rated but not counted (take 1 decides): {a['rerolls_rated_not_counted']}")
        L.append("Pairs (one outcome per fixture, by majority within this arm):")
        if not a["pairs"]:
            L.append("  no pair sheets in this arm")
        for p in a["pairs"]:
            v = p["verdict"]
            L.append(f"  {p['a']} vs {p['b']}: fixtures {p['fixtures']}; preferred {p['a']} in {p['wins_a']}, "
                     f"{p['b']} in {p['wins_b']}, no preference or no majority {p['ties']}; non-tied {v['n']}; "
                     f"exact sign-test p {v['p']:.6g}")
            if not p["held_out"]:
                L.append("    development fixtures: not a finding")
            else:
                word = "CLEAR DIFFERENCE" if v["verdict"] == "clear_difference" else "NO CLEAR DIFFERENCE"
                L.append(f"    {word} ({v['claim']}): {v['reason']}")
    if s["across_arms"]:
        L += ["", "== Across arms (counts never added together) =="]
        for c in s["across_arms"]:
            word = "CLEAR DIFFERENCE" if c["verdict"] == "clear_difference" else "NO CLEAR DIFFERENCE"
            L.append(f"  {c['a']} vs {c['b']}: {word}: {c['reason']}")
    return "\n".join(L).lstrip("\n")


# ---------------------------------------------------------------- CLI

def add_parsers(bs) -> None:
    c = bs.add_parser("order-seed", help="write a fresh 32-byte hex seed to a NEW file outside the repository; "
                                         "prints only its sha256")
    c.add_argument("--out", required=True)
    c.add_argument("--repo-root", help="the repository root (default: the one holding this code)")
    c = bs.add_parser("order", help="seed + fixture ids -> presentation order and first-left flags")
    c.add_argument("--seed-file", required=True)
    c.add_argument("--ids", required=True, help="comma-separated fixture ids")
    c.add_argument("--stage", required=True)
    c.add_argument("--out", required=True)
    c = bs.add_parser("anonymise", help="takes + seed + order -> review copies, packet.json (no candidate names) "
                                        "and a key kept outside the repository")
    c.add_argument("--takes", required=True)
    c.add_argument("--seed-file", required=True)
    c.add_argument("--order", required=True)
    c.add_argument("--out-dir", required=True)
    c.add_argument("--key-out", required=True)
    c.add_argument("--repo-root", help="the repository root (default: the one holding this code)")
    c = bs.add_parser("ratings-check", help="validate rating and pair sheets against the packet and the rubric")
    c.add_argument("--packet", required=True)
    c.add_argument("--rubric", required=True)
    c.add_argument("--set", required=True)
    c.add_argument("--dir", required=True, help="the development records folder")
    c.add_argument("--ratings", required=True, help="a folder of *.json sheets")
    c = bs.add_parser("ratings-summary", help="checked sheets + key -> per-arm descriptive figures and pair "
                                              "counts (arms never pooled; no ranking)")
    for f in ("packet", "key", "rubric", "set", "dir", "ratings"):
        c.add_argument(f"--{f}", required=True)
    for f, h in (("seal", "the held-out seal, with its opening recorded"), ("plan", "the frozen benchmark plan"),
                 ("order", "the order file the packet was made from")):
        c.add_argument(f"--{f}", help=h + " (needed for a held-out packet)")
    c.add_argument("--json", action="store_true", help="one JSON document, keys sorted")


def _run_checks(args):
    packet = _load_json(args.packet, "the packet")
    rubric = _load_json(args.rubric, "the rubric")
    setdoc = _load_json(args.set, "the set manifest")
    return check_ratings(packet, rubric, setdoc, args.dir, args.ratings), rubric, setdoc


def cmd(args) -> int:
    c = args.bench_plan_command
    try:
        if c == "order-seed":
            print(f"seed_sha256: {make_seed(args.out, args.repo_root)}")
            print("written: the seed file (never printed, never committed)")
            return 0
        if c == "order":
            order = make_order(_read_seed(args.seed_file), [i for i in args.ids.split(",") if i], args.stage)
            out = Path(args.out)
            if out.exists():
                raise RateError("the order file already exists; it is never overwritten")
            _write_new(out, _dump(order))
            print(f"fixtures ordered: {len(order['fixtures'])}")
            print(f"stage: {order['stage']}")
            print(f"seed_sha256: {order['seed_sha256']}")
            return 0
        if c == "anonymise":
            r = anonymise(args.takes, args.seed_file, args.order, args.out_dir, args.key_out, args.repo_root)
            print(f"review copies written: {r['takes']} take(s) across {r['fixtures']} fixture(s); "
                  f"{r['pairs']} pair(s) in the packet")
            print("Next: give the rater the review folder and the rubric only; the key stays with the principal")
            return 0
        res, rubric, setdoc = _run_checks(args)
        if c == "ratings-check":
            print(render_check(res))
            print("Next: " + ("fix the errors, then check again" if res["errors"] else
                              "the sheets are well formed; the summary may be run"))
            return 1 if res["errors"] else 0
        if res["errors"]:
            print(render_check(res))
            print("FAIL: the sheets have errors; no summary was made")
            return 1
        binding = None
        if res["role"] == "held_out":
            if not (args.seal and args.plan and args.order):
                raise RateError("B0: a held-out packet is summarised only with the opened seal, the frozen plan "
                                "and the order file (--seal, --plan, --order); no summary was made")
            binding = bind_held_out(res, setdoc, args.dir, seal=_load_json(args.seal, "the seal"),
                                    plan=_load_json(args.plan, "the plan"),
                                    order=_load_json(args.order, "the order file"))
        s = summarise(res, _load_json(args.key, "the key file"), rubric, binding)
        if args.json:
            print(json.dumps({"checks": {"gates": res["gates"]}, **s}, sort_keys=True, indent=2))
        else:
            print(render_check(res))
            print(render_summary(s))
        return 0
    except RateError as e:
        for m in e.messages:
            print(f"FAIL: {m}")
        return 1
    except (KeyError, TypeError, AttributeError, ValueError):
        print("FAIL: an input file is malformed (a required part is missing or of the wrong type)")
        return 1
