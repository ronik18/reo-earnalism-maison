"""benchfixtures: a deterministic check of the model-benchmark FIXTURE records and the held-out seal (package D2).

Spec: docs/media-studio/stack/fixtures/README.md and set.json. Pure: the only I/O is reading the files the caller names.
No network, no provider call, no spend. A record that passes is well formed, not rights-cleared or provider-ready.

ERRORS (exit 1): F1 shape, F2 identity, F3 counts, F4 task/duration/aspect, F5 prompt, F6 checklist, F7 reference,
F8 negative/audio/why/rights/nonce, F9 seal, F10 plan cross-check.
GATES (exit 0, `freezable: no`): H1 draft, H2 reference pending, H3 held-out set not sealed, H4 sealed and unopened.

Held-out text is never quoted: every message names a fixture id and a rule, never record text. While the seal's
`opened_at` is null the held-out folder is not read at all.
"""
import hashlib
import json
import re
from datetime import datetime, timezone
from pathlib import Path

SET_SCHEMA = "eav.benchmark-fixture-set/1"
RECORD_SCHEMA = "eav.benchmark-fixture/1"
SEAL_SCHEMA = "eav.benchmark-seal/1"
AUTHOR_NOTE = "written by a worker; the principal did not read the text"
VIDEO_CATS = "PMYRLX"
ID_RE = re.compile(r"^(D|HO)-([PMYRLXEA])-(S1|C[12]|[1-3])$")
HEX64 = re.compile(r"^[0-9a-f]{64}$")
HEX32 = re.compile(r"^[0-9a-f]{32}$")
SEAL_TIME = re.compile(r"^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ$")
RECORD_KEYS = ("schema", "id", "version", "status", "category", "pillar", "role", "set", "tasks", "prompt",
               "input_type", "reference", "reference_video", "duration_s", "aspect_ratio", "checklist", "negative",
               "audio", "why", "rights_note")
REF_KEYS = ("location", "sha256", "bytes", "media", "origin", "rights")
CHECK_KEYS = ("id", "kind", "statement", "source")
KINDS = ("factual", "visual", "motion", "identity", "text", "edit", "audio")
SEAL_KEYS = ("schema", "sealed_at", "storage", "author_note", "entries", "root_sha256", "opened_at", "opened_record")
ENTRY_KEYS = ("id", "category", "set", "tasks", "bytes", "sha256")
SET_KEYS = ("schema", "status", "aspect_ratio", "durations_s", "audio_seconds", "pillars", "expected", "negatives",
            "defect_ids", "forbidden_terms")
SET_OF = {"S1": "screening", "C1": "comparison", "C2": "comparison"}


# ---------------------------------------------------------------- small helpers

def _num(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool)


def _int(x, low=None):
    return isinstance(x, int) and not isinstance(x, bool) and (low is None or x >= low)


def _str(x):
    return isinstance(x, str) and x.strip() != ""


def _safe_key(k):
    return k if isinstance(k, str) and re.fullmatch(r"[A-Za-z_]{1,32}", k) else "<odd key>"


def norm_prompt(s):
    return re.sub(r"\s+", " ", s.lower()).strip()


def canonical_bytes(record) -> bytes:
    return (json.dumps(record, sort_keys=True, indent=2, ensure_ascii=False) + "\n").encode("utf-8")


def sha256_hex(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def _no_dupes(pairs):
    d = {}
    for k, v in pairs:
        if k in d:
            raise ValueError("duplicate key")
        d[k] = v
    return d


def parse_json(raw: bytes):
    """Bytes -> JSON value; raises ValueError (never quoting the content)."""
    try:
        return json.loads(raw.decode("utf-8"), object_pairs_hook=_no_dupes,
                          parse_constant=lambda c: (_ for _ in ()).throw(ValueError("non-finite number")))
    except UnicodeDecodeError:
        raise ValueError("not UTF-8")
    except ValueError:
        raise ValueError("not valid JSON")


def load_set(path) -> dict:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def parse_id(fid):
    """id -> (role, category, code) or None for an id that does not match or is not a legal combination."""
    if not isinstance(fid, str):
        return None
    m = ID_RE.match(fid)
    if not m:
        return None
    pre, cat, code = m.groups()
    if cat in VIDEO_CATS:
        ok = code in ("S1", "C1", "C2") if pre == "D" else code in ("1", "2")
    else:
        ok = (code in ("1", "2", "3")) if pre == "D" else code == "1"
    return (("development" if pre == "D" else "held_out"), cat, code) if ok else None


def set_of(role, cat, code):
    if cat == "E":
        return "editing"
    if cat == "A":
        return "audio"
    return "confirmation" if role == "held_out" else SET_OF[code]


def expected_tasks(cat):
    return {"E": ["image_edit"], "A": ["audio"]}.get(cat, ["video"])


def expected_held_out_ids(setdoc):
    ex = setdoc["expected"]
    ids = [f"HO-{c}-{i}" for c in VIDEO_CATS for i in range(1, ex["confirmation"][c] + 1)]
    ids += [f"HO-E-{i}" for i in range(1, ex["editing"]["held_out"] + 1)]
    ids += [f"HO-A-{i}" for i in range(1, ex["audio"]["held_out"] + 1)]
    return sorted(ids)


def _term_re(term):
    parts = [re.escape(p) for p in term.split()]
    return re.compile(r"(?<![A-Za-z0-9])" + r"\s+".join(parts) + r"(?![A-Za-z0-9])", re.IGNORECASE)


def _check_set(setdoc):
    """Shape problems of the set manifest itself (the contract the records are checked against)."""
    errors = []
    if not isinstance(setdoc, dict) or setdoc.get("schema") != SET_SCHEMA:
        return [f"F1: set manifest: schema is not {SET_SCHEMA}"]
    for k in SET_KEYS:
        if k not in setdoc:
            errors.append(f"F1: set manifest: missing key '{k}'")
    if setdoc.get("status") not in ("draft", "frozen"):
        errors.append("F1: set manifest: status is not draft or frozen")
    return errors


# ---------------------------------------------------------------- one record

def _check_ref(fid, name, ref, repo_root, errors, pending):
    where = f"{fid}: {name}"
    if not isinstance(ref, dict):
        errors.append(f"F7: {where} is not an object")
        return
    for k in REF_KEYS:
        if k not in ref:
            errors.append(f"F7: {where} missing key '{k}'")
    for k in sorted(set(ref) - set(REF_KEYS), key=str):
        errors.append(f"F7: {where} has unknown key '{_safe_key(k)}'")
    if any(k not in ref for k in REF_KEYS):
        return
    loc = ref["location"]
    ok_loc = is_pending = False
    if not isinstance(loc, str) or not (loc == "pending" or (loc.startswith("repo:") and loc[5:].strip())
                                        or (loc.startswith("private:") and loc[8:].strip())):
        errors.append(f"F7: {where} location is not repo:<path>, private:<key> or pending")
    elif loc == "pending":
        ok_loc = is_pending = True
        pending.append(f"{fid} {name}")
    elif loc.startswith("repo:") and (loc[5:].startswith(("/", "\\")) or re.match(r"^[A-Za-z]:", loc[5:])
                                      or ".." in re.split(r"[\\/]", loc[5:])):
        errors.append(f"F7: {where} repo path is absolute or contains '..'")
    else:
        ok_loc = True
    sha, size = ref["sha256"], ref["bytes"]
    if is_pending:
        if sha is not None or size is not None:
            errors.append(f"F7: {where} pending needs sha256 and bytes null")
    else:
        if not (isinstance(sha, str) and HEX64.match(sha)):
            errors.append(f"F7: {where} sha256 is not 64 lowercase hex")
        if not _int(size, 1):
            errors.append(f"F7: {where} bytes is not a positive whole number")
    want_media = "video" if name == "reference_video" else "image"
    if ref["media"] != want_media:
        errors.append(f"F7: {where} media must be {want_media}")
    for k in ("origin", "rights"):
        if not _str(ref[k]):
            errors.append(f"F7: {where} {k} is empty")
    if ok_loc and not is_pending and repo_root is not None and loc.startswith("repo:"):
        f = Path(repo_root) / loc[5:]
        if not f.is_file():
            errors.append(f"F7: {where} repository file does not exist")
        else:
            data = f.read_bytes()
            if _int(size, 1) and len(data) != size:
                errors.append(f"F7: {where} byte length does not match the file")
            if isinstance(sha, str) and HEX64.match(sha) and sha256_hex(data) != sha:
                errors.append(f"F7: {where} sha256 does not match the file")


def check_record(rec, setdoc, *, filename=None, repo_root=None, pending=None) -> list:
    """Errors (strings with a rule-code prefix) for one record. Never quotes record text."""
    errors = []
    pending = [] if pending is None else pending
    if not isinstance(rec, dict):
        return ["F1: record is not a JSON object"]
    fid = rec.get("id")
    tag = fid if isinstance(fid, str) and ID_RE.match(fid) else (filename or "record")
    if rec.get("schema") != RECORD_SCHEMA:
        errors.append(f"F1: {tag}: schema is not {RECORD_SCHEMA}")
    parsed = parse_id(fid)
    if parsed is None:
        errors.append(f"F1: {tag}: id is not a legal fixture id")
    elif filename is not None and filename != f"{fid}.json":
        errors.append(f"F1: {tag}: file name is not <id>.json")
    role = parsed[0] if parsed else rec.get("role")
    held = role == "held_out"
    allowed = RECORD_KEYS + (("seal_nonce",) if held else ())
    for k in allowed:
        if k not in rec:
            errors.append(f"F1: {tag}: missing key '{k}'")
    for k in sorted(set(rec) - set(allowed), key=str):
        errors.append(f"F1: {tag}: unknown key '{_safe_key(k)}'")
    if not _int(rec.get("version"), 1):
        errors.append(f"F1: {tag}: version is not a whole number of at least 1")
    if rec.get("status") not in ("draft", "frozen"):
        errors.append(f"F1: {tag}: status is not draft or frozen")
    if rec.get("input_type") not in ("text", "start_frame", "reference"):
        errors.append(f"F1: {tag}: input_type is not text, start_frame or reference")
    if not isinstance(rec.get("tasks"), list):
        errors.append(f"F1: {tag}: tasks is not a list")
    if rec.get("role") not in ("development", "held_out"):
        errors.append(f"F1: {tag}: role is not development or held_out")
    if rec.get("category") not in tuple("PMYRLXEA"):
        errors.append(f"F1: {tag}: category is not one of P M Y R L X E A")
    if rec.get("set") not in ("screening", "comparison", "confirmation", "editing", "audio"):
        errors.append(f"F1: {tag}: set is not a known set")

    cat = parsed[1] if parsed else None
    # F2 identity
    if parsed:
        _, _, code = parsed
        if rec.get("role") in ("development", "held_out") and rec.get("role") != parsed[0]:
            errors.append(f"F2: {tag}: role does not agree with the id")
        if rec.get("category") in tuple("PMYRLXEA") and rec.get("category") != cat:
            errors.append(f"F2: {tag}: category does not agree with the id")
        want_set = set_of(parsed[0], cat, code)
        if rec.get("set") in ("screening", "comparison", "confirmation", "editing", "audio") and rec["set"] != want_set:
            errors.append(f"F2: {tag}: set does not agree with the id")
        pill = (setdoc.get("pillars") or {}).get(cat)
        if rec.get("pillar") != pill:
            errors.append(f"F2: {tag}: pillar does not agree with set.json for category {cat}")

    # F4 tasks, duration, aspect
    tasks = rec.get("tasks")
    video_edit = False
    if parsed and isinstance(tasks, list):
        if cat == "E":
            video_edit = "video_edit" in tasks
            if tasks == ["image_edit"]:
                pass
            elif tasks == ["image_edit", "video_edit"]:
                if held:
                    errors.append(f"F4: {tag}: a held-out editing fixture may not list video_edit")
            else:
                errors.append(f"F4: {tag}: tasks must be [image_edit] or [image_edit, video_edit]")
        elif tasks != expected_tasks(cat):
            errors.append(f"F4: {tag}: tasks must be {json.dumps(expected_tasks(cat))}")
    dur = rec.get("duration_s")
    if parsed:
        dset = setdoc.get("durations_s") or {}
        if cat == "A":
            lo, hi = (setdoc.get("audio_seconds") or {}).get("min"), (setdoc.get("audio_seconds") or {}).get("max")
            if not _num(dur):
                errors.append(f"F4: {tag}: duration_s is not a number")
            elif lo is not None and not lo <= dur <= hi:
                errors.append(f"F4: {tag}: duration_s is outside the audio range {lo} to {hi}")
        elif cat == "E":
            if video_edit:
                if not _num(dur) or dur != dset.get("video_edit"):
                    errors.append(f"F4: {tag}: duration_s must be {dset.get('video_edit')} for video_edit")
            elif dur is not None:
                errors.append(f"F4: {tag}: duration_s must be null for image-only editing")
        else:
            want = dset.get(set_of(*parsed[:2], parsed[2]))
            if not _num(dur) or dur != want:
                errors.append(f"F4: {tag}: duration_s must be {want}")
        asp = rec.get("aspect_ratio")
        if cat == "A":
            if asp is not None:
                errors.append(f"F4: {tag}: aspect_ratio must be null for audio")
        elif asp != setdoc.get("aspect_ratio"):
            errors.append(f"F4: {tag}: aspect_ratio must be {setdoc.get('aspect_ratio')}")

    # F5 prompt
    prompt = rec.get("prompt")
    if not isinstance(prompt, str):
        errors.append(f"F5: {tag}: prompt is not text")
    else:
        if not 40 <= len(prompt) <= 1200:
            errors.append(f"F5: {tag}: prompt length {len(prompt)} is outside 40 to 1200")
        for term in setdoc.get("forbidden_terms") or []:
            if _term_re(term).search(prompt):
                errors.append(f"F5: {tag}: prompt contains the forbidden term '{term}'")

    # F6 checklist
    cl = rec.get("checklist")
    if not isinstance(cl, list) or not 3 <= len(cl) <= 6:
        errors.append(f"F6: {tag}: checklist must be a list of 3 to 6 items")
    else:
        seen = set()
        for i, it in enumerate(cl, 1):
            w = f"F6: {tag}: item {i}"
            if not isinstance(it, dict):
                errors.append(f"{w} is not an object")
                continue
            for k in CHECK_KEYS:
                if k not in it:
                    errors.append(f"{w} missing key '{k}'")
            for k in sorted(set(it) - set(CHECK_KEYS), key=str):
                errors.append(f"{w} has unknown key '{_safe_key(k)}'")
            if any(k not in it for k in CHECK_KEYS):
                continue
            if it["id"] != f"c{i}":
                errors.append(f"{w} id is not c{i}")
            if it["kind"] not in KINDS:
                errors.append(f"{w} kind is not in the list")
            if not _str(it["statement"]):
                errors.append(f"{w} statement is empty")
            else:
                n = norm_prompt(it["statement"])
                if n in seen:
                    errors.append(f"{w} statement repeats an earlier one")
                seen.add(n)
            if it["kind"] == "factual":
                if not _str(it["source"]):
                    errors.append(f"{w} factual needs a source")
            elif it["source"] is not None:
                errors.append(f"{w} source must be null unless factual")

    # F7 reference
    it_ = rec.get("input_type")
    ref = rec.get("reference")
    if it_ == "text":
        if ref is not None:
            errors.append(f"F7: {tag}: reference must be null for input_type text")
    elif it_ in ("start_frame", "reference"):
        _check_ref(tag, "reference", ref, repo_root, errors, pending)
    if cat == "E" and it_ != "reference":
        errors.append(f"F7: {tag}: editing needs input_type reference")
    if cat == "A" and it_ != "text":
        errors.append(f"F7: {tag}: audio needs input_type text")
    rv = rec.get("reference_video")
    if parsed and isinstance(tasks, list):
        if video_edit:
            _check_ref(tag, "reference_video", rv, repo_root, errors, pending)
        elif rv is not None:
            errors.append(f"F7: {tag}: reference_video must be null without a video_edit task")

    # F8 negative, audio, why, rights, nonce
    neg = rec.get("negative")
    if neg is not None:
        ids = set(setdoc.get("defect_ids") or [])
        if not isinstance(neg, dict) or set(neg) != {"targets", "provocation"}:
            errors.append(f"F8: {tag}: negative must be null or exactly {{targets, provocation}}")
        else:
            t = neg["targets"]
            if not isinstance(t, list) or not t:
                errors.append(f"F8: {tag}: negative targets must be a non-empty list")
            else:
                if any(not isinstance(x, str) or x not in ids for x in t):
                    errors.append(f"F8: {tag}: negative targets hold an id not in defect_ids")
                if len(set(x for x in t if isinstance(x, str))) != len([x for x in t if isinstance(x, str)]):
                    errors.append(f"F8: {tag}: negative targets repeat an id")
            if not _str(neg["provocation"]):
                errors.append(f"F8: {tag}: negative provocation is empty")
    aud = rec.get("audio")
    if parsed:
        if cat != "A":
            if aud is not None:
                errors.append(f"F8: {tag}: audio must be null unless category A")
        elif not isinstance(aud, dict) or set(aud) != {"kind", "language", "text"}:
            errors.append(f"F8: {tag}: audio must be exactly {{kind, language, text}}")
        elif aud["kind"] == "narration":
            if aud["language"] not in ("en", "bn"):
                errors.append(f"F8: {tag}: narration language is not en or bn")
            if not _str(aud["text"]):
                errors.append(f"F8: {tag}: narration text is empty")
        elif aud["kind"] in ("music", "sfx"):
            if aud["language"] is not None or aud["text"] is not None:
                errors.append(f"F8: {tag}: music and sfx need language and text null")
        else:
            errors.append(f"F8: {tag}: audio kind is not narration, music or sfx")
    why = rec.get("why")
    if not isinstance(why, str) or len(why.strip()) < 20:
        errors.append(f"F8: {tag}: why is shorter than 20 characters")
    if not _str(rec.get("rights_note")):
        errors.append(f"F8: {tag}: rights_note is empty")
    if held and not (isinstance(rec.get("seal_nonce"), str) and HEX32.match(rec["seal_nonce"])):
        errors.append(f"F8: {tag}: seal_nonce must be 32 lowercase hex characters")
    return errors


# ---------------------------------------------------------------- the folders

def _read_dir(d, errors):
    """{id: record} for the *.json files of a folder; shape/identity problems go to errors."""
    recs = {}
    for f in sorted(Path(d).glob("*.json")):
        try:
            rec = parse_json(f.read_bytes())
        except (OSError, ValueError) as e:
            errors.append(f"F1: {f.name}: unreadable record ({e})")
            continue
        recs.setdefault(f.name, rec)
    return recs


def _dev_records(dev_dir, setdoc, repo_root, errors, pending):
    """Check every development record; return the list of (id, record) that carry a usable id."""
    out, ids = [], {}
    if not Path(dev_dir).is_dir():
        errors.append("F1: the development folder does not exist")
        return out
    for name, rec in _read_dir(dev_dir, errors).items():
        errors.extend(check_record(rec, setdoc, filename=name, repo_root=repo_root, pending=pending))
        fid = rec.get("id") if isinstance(rec, dict) else None
        p = parse_id(fid)
        if p is None:
            continue
        if p[0] != "development":
            errors.append(f"F2: {fid}: a held-out record sits in the development folder")
            continue
        if fid in ids:
            errors.append(f"F2: {fid}: duplicate id (also in {ids[fid]})")
            continue
        ids[fid] = name
        out.append((fid, rec))
    return sorted(out, key=lambda x: x[0])


def _prompt_dupes(pairs, errors):
    seen = {}
    for fid, rec in pairs:
        p = rec.get("prompt") if isinstance(rec, dict) else None
        if not isinstance(p, str):
            continue
        n = norm_prompt(p)
        if n in seen:
            errors.append(f"F5: {fid}: prompt is the same as {seen[n]}")
        else:
            seen[n] = fid


def _dev_counts(pairs, setdoc, errors):
    ex = setdoc["expected"]
    found = {"screening": {c: 0 for c in VIDEO_CATS}, "comparison": {c: 0 for c in VIDEO_CATS},
             "editing": 0, "audio": 0, "video_edit": 0}
    neg = {c: 0 for c in VIDEO_CATS}
    neg_total = 0
    for fid, rec in pairs:
        role, cat, code = parse_id(fid)
        if cat in VIDEO_CATS:
            found[SET_OF[code]][cat] += 1
            if rec.get("negative") is not None:
                neg[cat] += 1
        elif cat == "E":
            found["editing"] += 1
            if isinstance(rec.get("tasks"), list) and "video_edit" in rec["tasks"]:
                found["video_edit"] += 1
        else:
            found["audio"] += 1
        if rec.get("negative") is not None:
            neg_total += 1
    for s in ("screening", "comparison"):
        for c in VIDEO_CATS:
            if found[s][c] != ex[s][c]:
                errors.append(f"F3: development {s} {c}: found {found[s][c]}, expected {ex[s][c]}")
    for key, want in (("editing", ex["editing"]["development"]), ("audio", ex["audio"]["development"]),
                      ("video_edit", ex["editing"]["video_edit"])):
        if found[key] != want:
            errors.append(f"F3: development {key}: found {found[key]}, expected {want}")
    nm = setdoc["negatives"]
    if neg_total < nm["development_min"]:
        errors.append(f"F8: development negatives: {neg_total} found, at least {nm['development_min']} needed")
    for c in VIDEO_CATS:
        if neg[c] < nm["each_video_category_min"]:
            errors.append(f"F8: development negatives in category {c}: {neg[c]} found, at least "
                          f"{nm['each_video_category_min']} needed")
    return found, {"development": neg_total, "by_category": neg}


# ---------------------------------------------------------------- the seal

def _root(entries):
    return sha256_hex("".join(f"{e['id']} {e['sha256']}\n" for e in sorted(entries, key=lambda e: e["id"])).encode())


def _check_storage(storage, errors):
    if not _str(storage):
        errors.append("F9: seal: storage is empty")
    elif re.search(r"[0-9a-fA-F]{32}", storage) or "http" in storage.lower():
        errors.append("F9: seal: storage holds an account-like token or a link")


def _check_seal(seal, setdoc, errors):
    """Shape and arithmetic of the seal; returns the entries that are usable (dicts with a known id)."""
    if not isinstance(seal, dict):
        errors.append("F9: seal is not a JSON object")
        return []
    if seal.get("schema") != SEAL_SCHEMA:
        errors.append(f"F9: seal: schema is not {SEAL_SCHEMA}")
    for k in SEAL_KEYS:
        if k not in seal:
            errors.append(f"F9: seal: missing key '{k}'")
    for k in sorted(set(seal) - set(SEAL_KEYS), key=str):
        errors.append(f"F9: seal: unknown key '{_safe_key(k)}'")
    if "sealed_at" in seal and not (isinstance(seal["sealed_at"], str) and SEAL_TIME.match(seal["sealed_at"])):
        errors.append("F9: seal: sealed_at is not an ISO time to the second ending in Z")
    if "storage" in seal:
        _check_storage(seal["storage"], errors)
    if "author_note" in seal and not _str(seal["author_note"]):
        errors.append("F9: seal: author_note is empty")
    if "opened_at" in seal and "opened_record" in seal:
        oa, orec = seal["opened_at"], seal["opened_record"]
        if oa is None:
            if orec is not None:
                errors.append("F9: seal: opened_record must be null while opened_at is null")
        elif not (isinstance(oa, str) and SEAL_TIME.match(oa)):
            errors.append("F9: seal: opened_at is neither null nor an ISO time to the second ending in Z")
        elif not _str(orec):
            errors.append("F9: seal: an opened seal needs opened_record (where the stage 3 start is recorded)")
    entries = seal.get("entries")
    if not isinstance(entries, list):
        if "entries" in seal:
            errors.append("F9: seal: entries is not a list")
        return []
    want = expected_held_out_ids(setdoc)
    good, ids = [], []
    for e in entries:
        if not isinstance(e, dict) or set(e) != set(ENTRY_KEYS):
            errors.append("F9: seal: an entry does not have exactly id, category, set, tasks, bytes, sha256")
            continue
        eid = e["id"]
        ids.append(eid)
        p = parse_id(eid)
        if p is None or p[0] != "held_out":
            errors.append("F9: seal: an entry id is not a held-out fixture id")
            continue
        if e["category"] != p[1] or e["set"] != set_of(*p) or e["tasks"] != expected_tasks(p[1]):
            errors.append(f"F9: seal: entry {eid} does not agree with its id")
        if not _int(e["bytes"], 1):
            errors.append(f"F9: seal: entry {eid} bytes is not a positive whole number")
        if not (isinstance(e["sha256"], str) and HEX64.match(e["sha256"])):
            errors.append(f"F9: seal: entry {eid} sha256 is not 64 lowercase hex")
        good.append(e)
    if sorted(ids, key=str) != want:
        miss = sorted(set(want) - set(ids))
        extra = sorted(set(i for i in ids if isinstance(i, str)) - set(want))
        errors.append(f"F9: seal: entry ids are not exactly the {len(want)} expected held-out ids"
                      f" (missing {', '.join(miss) or 'none'}; unexpected {', '.join(extra) or 'none'}"
                      f"{'; repeated ids' if len(set(ids)) != len(ids) else ''})")
    if len(set(ids)) == len(ids) and all(isinstance(e.get("sha256"), str) for e in good) and len(good) == len(entries):
        if seal.get("root_sha256") != _root(good):
            errors.append("F9: seal: root_sha256 does not match the entries")
    elif "root_sha256" in seal and not (isinstance(seal["root_sha256"], str) and HEX64.match(seal["root_sha256"])):
        errors.append("F9: seal: root_sha256 is not 64 lowercase hex")
    return good


def _read_seal(seal):
    """(seal dict or None, error or None, exists). Accepts a dict or a path."""
    if seal is None:
        return None, None, False
    if isinstance(seal, dict):
        return seal, None, True
    p = Path(seal)
    if not p.is_file():
        return None, None, False
    try:
        return parse_json(p.read_bytes()), None, True
    except (OSError, ValueError) as e:
        return None, f"F9: seal file is unreadable ({e})", True


def _read_held_out(held_dir, entries, setdoc, dev_prompts, repo_root, errors, pending, seal_mode=False):
    """Read the held-out files named by entries; check hash, length, record rules. Returns (records, drafts)."""
    recs, drafts = [], 0
    for e in entries:
        eid = e["id"]
        f = Path(held_dir) / f"{eid}.json"
        try:
            raw = f.read_bytes()
        except OSError:
            errors.append(f"F9: {eid}: held-out file is missing or unreadable")
            continue
        if len(raw) != e["bytes"]:
            errors.append(f"F9: {eid}: held-out file byte length does not match the seal")
        if sha256_hex(raw) != e["sha256"]:
            errors.append(f"F9: {eid}: held-out file sha256 does not match the seal")
        try:
            rec = parse_json(raw)
        except ValueError as ex:
            errors.append(f"F1: {eid}: unreadable record ({ex})")
            continue
        errs = check_record(rec, setdoc, filename=f.name, repo_root=repo_root, pending=pending)
        errors.extend(errs)
        if isinstance(rec, dict):
            if rec.get("id") != eid:
                errors.append(f"F2: {eid}: record id does not match the seal entry")
            if rec.get("role") != "held_out":
                errors.append(f"F2: {eid}: role is not held_out")
            if rec.get("status") == "draft":
                drafts += 1
        recs.append((eid, rec))
    _prompt_dupes(recs, errors)
    for eid, rec in recs:
        p = rec.get("prompt") if isinstance(rec, dict) else None
        if isinstance(p, str) and norm_prompt(p) in dev_prompts:
            errors.append(f"F5: {eid}: held-out prompt equals the development prompt of {dev_prompts[norm_prompt(p)]}")
    n = sum(1 for _, r in recs if isinstance(r, dict) and r.get("negative") is not None)
    need = setdoc["negatives"]["held_out_min"]
    if len(recs) == len(entries) and n < need:
        errors.append(f"F8: held-out negatives: {n} found, at least {need} needed")
    return recs, drafts, n


def _dev_prompts(pairs):
    return {norm_prompt(r["prompt"]): fid for fid, r in pairs if isinstance(r.get("prompt"), str)}


# ---------------------------------------------------------------- check

def _plan_errors(plan, setdoc, errors):
    ex = setdoc["expected"]
    screening_total = sum(ex["screening"].values())
    cmp_total = sum(ex["comparison"].values())
    conf_total = sum(ex["confirmation"].values())
    stages = plan.get("stages") if isinstance(plan, dict) else None
    stages = stages if isinstance(stages, list) else []

    def arms(purpose):
        for st in stages:
            if isinstance(st, dict) and st.get("purpose") == purpose:
                for a in st.get("arms") or []:
                    if isinstance(a, dict):
                        yield a

    def find(purpose, kind, aid=None, held=None):
        for a in arms(purpose):
            if a.get("kind") != kind or (aid is not None and a.get("id") != aid):
                continue
            if held is not None and a.get("held_out") is not held:
                continue
            return a
        return None

    def need(label, arm, key, want):
        if arm is None:
            errors.append(f"F10: plan: {label} arm is missing")
        elif arm.get(key) != want or isinstance(arm.get(key), bool):
            errors.append(f"F10: plan: {label} arm has {key} {arm.get(key)}, the set expects {want}")

    need("screening 'video'", find("screening", "fixed", "video"), "fixtures", screening_total)
    need("screening 'image-edit'", find("screening", "fixed", "image-edit"), "fixtures", ex["editing"]["development"])
    need("screening 'video-edit'", find("screening", "fixed", "video-edit"), "fixtures", ex["editing"]["video_edit"])
    need("selection paired (held_out false)", find("selection", "paired", held=False), "fixtures_available", cmp_total)
    need("confirmation paired (held_out true)", find("confirmation", "paired", held=True), "fixtures_available",
         conf_total)


def check(dev_dir, setdoc, *, seal=None, plan=None, held_out_dir=None, repo_root=None) -> dict:
    errors, gates, pending = [], [], []
    errors.extend(_check_set(setdoc))
    if errors:
        return {"errors": errors, "gates": gates, "counts": {}, "negatives": {}, "freezable": False,
                "fixtures": []}
    pairs = _dev_records(dev_dir, setdoc, repo_root, errors, pending)
    _prompt_dupes(pairs, errors)
    found, negs = _dev_counts(pairs, setdoc, errors)
    counts = {"development": found, "held_out": None}
    drafts = sum(1 for _, r in pairs if r.get("status") == "draft")
    total = len(pairs)

    sdoc, serr, exists = _read_seal(seal)
    if serr:
        errors.append(serr)
    entries = []
    if sdoc is not None:
        entries = _check_seal(sdoc, setdoc, errors)
        ex = setdoc["expected"]
        ho = {"confirmation": {c: 0 for c in VIDEO_CATS}, "editing": 0, "audio": 0}
        for e in entries:
            _, cat, _ = parse_id(e["id"])
            if cat in VIDEO_CATS:
                ho["confirmation"][cat] += 1
            else:
                ho["editing" if cat == "E" else "audio"] += 1
        counts["held_out"] = ho
        if isinstance(sdoc.get("entries"), list) and len(set(e["id"] for e in entries)) == len(entries):
            for c in VIDEO_CATS:
                if ho["confirmation"][c] != ex["confirmation"][c]:
                    errors.append(f"F3: held-out confirmation {c}: sealed {ho['confirmation'][c]}, expected "
                                  f"{ex['confirmation'][c]}")
            for k in ("editing", "audio"):
                if ho[k] != ex[k]["held_out"]:
                    errors.append(f"F3: held-out {k}: sealed {ho[k]}, expected {ex[k]['held_out']}")
        if "opened_at" in sdoc and sdoc["opened_at"] is None:
            gates.append("H4: held-out text sealed and unopened (the normal state before stage 3); it is not read")
            if held_out_dir is not None:
                errors.append("F9: held-out folder refused: the seal's opened_at is null, no held-out file was read")
        elif held_out_dir is not None and not (isinstance(sdoc.get("opened_at"), str)
                                               and SEAL_TIME.match(sdoc["opened_at"])
                                               and _str(sdoc.get("opened_record"))):
            errors.append("F9: held-out folder refused: the opening is not recorded (opened_at and opened_record), "
                          "no held-out file was read")
        elif held_out_dir is not None and entries:
            recs, hd, hn = _read_held_out(held_out_dir, entries, setdoc, _dev_prompts(pairs), repo_root, errors,
                                          pending)
            drafts += hd
            total += len(recs)
            negs["held_out"] = hn
    else:
        gates.append("H3: held-out set not sealed" + (" (the seal file does not exist)" if seal is not None
                                                      and not exists else ""))
        if held_out_dir is not None:
            errors.append("F9: held-out folder refused: there is no seal to check it against")

    if plan is not None:
        pl = plan
        if not isinstance(plan, dict):
            try:
                pl = parse_json(Path(plan).read_bytes())
            except (OSError, ValueError) as e:
                errors.append(f"F10: plan is unreadable ({e})")
                pl = None
        if pl is not None:
            _plan_errors(pl, setdoc, errors)

    if setdoc.get("status") == "draft" or drafts:
        gates.append(f"H1: draft: the set manifest is {setdoc.get('status')} and {drafts} of {total} records read are "
                     "draft")
    for p in sorted(pending):
        gates.append(f"H2: reference location is pending ({p})")
    return {"errors": errors, "gates": gates, "counts": counts, "negatives": negs,
            "freezable": not errors and not gates, "fixtures": [fid for fid, _ in pairs]}


# ---------------------------------------------------------------- seal build

class SealError(Exception):
    def __init__(self, errors):
        super().__init__("; ".join(errors))
        self.errors = errors


def build_seal(held_out_dir, setdoc, dev_dir, *, storage, sealed_at) -> dict:
    """Validate the held-out folder with every record rule and return the seal document (nothing is written)."""
    errors, pending = [], []
    errors.extend(_check_set(setdoc))
    if errors:
        raise SealError(errors)
    _check_storage(storage, errors)
    if not (isinstance(sealed_at, str) and SEAL_TIME.match(sealed_at)):
        errors.append("F9: seal: sealed_at is not an ISO time to the second ending in Z")
    want = expected_held_out_ids(setdoc)
    hd = Path(held_out_dir)
    if not hd.is_dir():
        raise SealError(errors + ["F9: the held-out folder does not exist"])
    names = sorted(f.name for f in hd.glob("*.json"))
    have = [n[:-5] for n in names]
    if have != want:
        errors.append("F9: held-out files are not exactly the expected ids (missing "
                      f"{', '.join(sorted(set(want) - set(have))) or 'none'}; unexpected "
                      f"{', '.join(sorted(set(have) - set(want))) or 'none'})")
    dev_errors = []
    pairs = _dev_records(dev_dir, setdoc, None, dev_errors, [])
    if dev_errors:
        errors.append(f"F9: the development folder has {len(dev_errors)} error(s); fix it before sealing")
    entries, recs = [], []
    for eid in want:
        if eid not in have:
            continue
        raw = (hd / f"{eid}.json").read_bytes()
        try:
            rec = parse_json(raw)
        except ValueError as e:
            errors.append(f"F1: {eid}: unreadable record ({e})")
            continue
        errs = check_record(rec, setdoc, filename=f"{eid}.json", pending=pending)
        errors.extend(errs)
        if isinstance(rec, dict):
            if rec.get("id") != eid:
                errors.append(f"F2: {eid}: record id does not match the file")
            if rec.get("role") != "held_out":
                errors.append(f"F2: {eid}: role is not held_out")
            if raw != canonical_bytes(rec):
                errors.append(f"F1: {eid}: stored bytes are not the canonical form")
        recs.append((eid, rec))
        p = parse_id(eid)
        entries.append({"id": eid, "category": p[1], "set": set_of(*p), "tasks": expected_tasks(p[1]),
                        "bytes": len(raw), "sha256": sha256_hex(raw)})
    _prompt_dupes(recs, errors)
    dp = _dev_prompts(pairs)
    for eid, rec in recs:
        p = rec.get("prompt") if isinstance(rec, dict) else None
        if isinstance(p, str) and norm_prompt(p) in dp:
            errors.append(f"F5: {eid}: held-out prompt equals the development prompt of {dp[norm_prompt(p)]}")
    n = sum(1 for _, r in recs if isinstance(r, dict) and r.get("negative") is not None)
    if n < setdoc["negatives"]["held_out_min"]:
        errors.append(f"F8: held-out negatives: {n} found, at least {setdoc['negatives']['held_out_min']} needed")
    if errors:
        raise SealError(errors)
    return {"schema": SEAL_SCHEMA, "sealed_at": sealed_at, "storage": storage, "author_note": AUTHOR_NOTE,
            "entries": entries, "root_sha256": _root(entries), "opened_at": None, "opened_record": None}


def write_seal(held_out_dir, setdoc, dev_dir, out, *, storage, sealed_at) -> dict:
    """build_seal, then write it once. Never overwrites: an existing --out is refused."""
    out = Path(out)
    if out.exists():
        raise SealError([f"F9: {out.name} already exists; a seal is written once and never overwritten"])
    seal = build_seal(held_out_dir, setdoc, dev_dir, storage=storage, sealed_at=sealed_at)
    try:
        with open(out, "x", encoding="utf-8") as fh:
            fh.write(json.dumps(seal, sort_keys=True, indent=2, ensure_ascii=False) + "\n")
    except FileExistsError:
        raise SealError([f"F9: {out.name} already exists; a seal is written once and never overwritten"])
    return seal


# ---------------------------------------------------------------- render and CLI

def render(result: dict) -> str:
    L = [f"fixtures found: {len(result['fixtures'])}"]
    dev = result["counts"].get("development") if result["counts"] else None
    if dev:
        for s in ("screening", "comparison"):
            L.append(f"  development {s}: " + " ".join(f"{c}={n}" for c, n in dev[s].items()))
        L.append(f"  development editing: {dev['editing']} (video_edit {dev['video_edit']}), audio: {dev['audio']}")
    ho = result["counts"].get("held_out") if result["counts"] else None
    if ho:
        L.append("  held-out sealed: " + " ".join(f"{c}={n}" for c, n in ho["confirmation"].items()) +
                 f" E={ho['editing']} A={ho['audio']}")
    ng = result.get("negatives") or {}
    if ng:
        L.append(f"  negatives: development {ng['development']} by category "
                 + " ".join(f"{c}={n}" for c, n in ng["by_category"].items())
                 + (f"; held-out {ng['held_out']}" if "held_out" in ng else ""))
    for e in result["errors"]:
        L.append(f"ERROR {e}")
    for g in result["gates"]:
        L.append(f"GATE {g}")
    L.append(f"freezable: {'yes' if result['freezable'] else 'no'}")
    return "\n".join(L)


def add_parsers(bs) -> None:
    c = bs.add_parser("fixtures-check", help="fixture records (and the seal) -> errors (exit 1), gates, freezable")
    c.add_argument("--dir", required=True, help="the development records folder")
    c.add_argument("--set", required=True, help="the eav.benchmark-fixture-set/1 manifest")
    c.add_argument("--seal", help="the eav.benchmark-seal/1 file (absent file: gate H3)")
    c.add_argument("--plan", help="an eav.benchmark-plan/1 file for the fixture-count cross-check")
    c.add_argument("--held-out", help="the held-out folder (read only when the seal says it is opened)")
    c.add_argument("--repo-root", help="the repository root, to verify repo: references")
    c.add_argument("--json", action="store_true", help="one JSON document, keys sorted")
    s = bs.add_parser("fixtures-seal", help="validate the held-out records and write the seal once (prints ids, "
                                            "counts and hashes only)")
    s.add_argument("--held-out", required=True)
    s.add_argument("--dev", required=True)
    s.add_argument("--set", required=True)
    s.add_argument("--out", required=True)
    s.add_argument("--storage", required=True, help="where the text is kept, in words (no link, no account id)")
    s.add_argument("--sealed-at", help="ISO time to the second ending in Z (default: now, UTC)")


def cmd(args) -> int:
    try:
        setdoc = load_set(args.set)
    except (OSError, ValueError) as e:
        print(f"FAIL: cannot read the set manifest: {e}")
        return 1
    if args.bench_plan_command == "fixtures-seal":
        at = args.sealed_at or datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        try:
            seal = write_seal(args.held_out, setdoc, args.dev, args.out, storage=args.storage, sealed_at=at)
        except (KeyError, TypeError, AttributeError):
            print("FAIL: the set manifest is malformed (a required part is missing or of the wrong type)")
            return 1
        except SealError as e:
            for m in e.errors:
                print(f"FAIL: {m}")
            print("Next: fix the held-out records or the options, then seal again; nothing was written")
            return 1
        for en in seal["entries"]:
            print(f"{en['id']} {en['sha256']} {en['bytes']}")
        print(f"entries: {len(seal['entries'])}")
        print(f"root_sha256: {seal['root_sha256']}")
        print(f"written: {args.out} (opened_at null; the held-out text stays unread)")
        print("Next: commit the seal file only; keep the held-out records in the private storage")
        return 0
    try:
        r = check(args.dir, setdoc, seal=args.seal, plan=args.plan, held_out_dir=args.held_out,
                  repo_root=args.repo_root)
    except OSError as e:
        print(f"FAIL: cannot read: {e.__class__.__name__}")
        return 1
    except (KeyError, TypeError, AttributeError):
        print("FAIL: the set manifest is malformed (a required part is missing or of the wrong type)")
        return 1
    if args.json:
        print(json.dumps(r, sort_keys=True, indent=2))
        return 1 if r["errors"] else 0
    print(render(r))
    print("Next: " + ("fix the errors, then check again" if r["errors"] else
                      "close the gates (final records, real references, the seal, its opening at stage 3), "
                      "then check again" if r["gates"] else
                      "the fixture set is complete; freezing it is the principal's decision"))
    return 1 if r["errors"] else 0
