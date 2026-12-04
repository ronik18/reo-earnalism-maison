"""The adherence review hand-off (episodic films design 7.2.4, owner answer 4): the 20-point adherence component of the
shot score is root's Claude vision review of each still (or Wan take) against its shot-plan line. It crosses lanes
through files, and each file has ONE writer:

  eav (this module)  quality/shots/review-request-<job>-<k>.json   one per batch of at most 36 shots, with its sheets
                     quality/shots/review-sheet-<job>-<k>-<s>.jpg  6 tiles each, >= 640 px wide, the plan line beside it
                     quality/shots/review-requests-<job>.json       the index: how many batches the job needs (may be 0)
  root's session     quality/shots/review-<job>-<k>.json            the record, written by root ONLY; eav only reads it

A review entry names the shot by key, take, the sha256 of its media and the sha256 of its plan line. An entry whose
hashes differ from the request's is ignored (the shot is asked for again); an entry whose media and plan line did not
change in a later job is reused (find_review), so the cut needs no second review. Nothing here spends money, calls a
model or reads the network: the picture of a shot is looked at by a person (root), not by this code.
"""
import hashlib
import json
import textwrap
from pathlib import Path

REQUEST_SCHEMA = "earnalism.audiovisual-review-request.v1"
INDEX_SCHEMA = "earnalism.audiovisual-review-request-index.v1"
REVIEW_SCHEMA = "earnalism.audiovisual-adherence-review.v1"
REVIEWER = "claude-root-session"
SHOTS_PER_SHEET = 6
SHEETS_PER_BATCH = 6
SHOTS_PER_BATCH = SHOTS_PER_SHEET * SHEETS_PER_BATCH
TILE_MIN_W = 640
TEXT_W, PAD, FONT_PX = 560, 14, 17
PLAN_FIELDS = ("subject", "framing", "layer", "motion", "bible_refs", "fidelity")
ADHERENCE = ("match", "partial", "contradicts")
PERIOD = ("clean", "review", "anachronism")
HANDS = ("ok", "review", "defect")
FONTS = ("/usr/share/fonts/truetype/freefont/FreeSans.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf")


def shots_dir(root) -> Path:
    return Path(root) / "quality" / "shots"


def request_path(root, job_id, k) -> Path:
    return shots_dir(root) / f"review-request-{job_id}-{k}.json"


def review_path(root, job_id, k) -> Path:
    return shots_dir(root) / f"review-{job_id}-{k}.json"


def index_path(root, job_id) -> Path:
    return shots_dir(root) / f"review-requests-{job_id}.json"


def _sheet_path(root, job_id, k, s) -> Path:
    return shots_dir(root) / f"review-sheet-{job_id}-{k}-{s}.jpg"


def plan_line(shot: dict, fidelity="") -> dict:
    """The plan line root reviews against: the shot's subject, framing, layer, motion and bible_refs, and its scene's
    fidelity note (R7)."""
    return {"subject": shot.get("subject") or "", "framing": shot.get("framing") or "", "layer": shot.get("layer") or "",
            "motion": shot.get("motion") or "", "bible_refs": list(shot.get("bible_refs") or []),
            "fidelity": fidelity or ""}


def plan_line_sha256(line: dict) -> str:
    return hashlib.sha256(json.dumps({k: line.get(k) for k in PLAN_FIELDS}, sort_keys=True,
                                      ensure_ascii=False).encode("utf-8")).hexdigest()


def _rel(root, path) -> str:
    try:
        return Path(path).resolve().relative_to(Path(root).resolve()).as_posix()
    except ValueError:
        return Path(path).resolve().as_posix()


def _read(path):
    try:
        doc = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return doc if isinstance(doc, dict) else None


def _ident(e) -> tuple:
    return (e.get("key"), e.get("take"), e.get("media_sha256"), e.get("plan_line_sha256"))


# ------------------------------------------------------------------------------------------------ the sheets
def _font():
    from PIL import ImageFont
    for f in FONTS:
        try:
            return ImageFont.truetype(f, FONT_PX)
        except OSError:
            continue
    return ImageFont.load_default(size=FONT_PX)


def _lines(entry) -> list:
    pl = entry["plan_line"]
    head = entry["key"] + (f"  (take {entry['take']})" if entry.get("take") else "")
    body = [f"subject: {pl['subject']}", f"framing: {pl['framing']}   layer: {pl['layer']}   motion: {pl['motion']}",
            f"bible_refs: {', '.join(pl['bible_refs']) or '(none)'}", f"scene fidelity: {pl['fidelity'] or '(none)'}"]
    if entry.get("frames_at"):
        body.append("frames at " + ", ".join(f"{round(f * 100)} %" for f in entry["frames_at"]))
    out = [head]
    for b in body:
        out += textwrap.wrap(b, 48) or [""]
    return out


def _fit(im, w):
    from PIL import Image
    return im.convert("RGB").resize((w, max(1, round(im.height * w / im.width))), Image.LANCZOS)


def _draw_sheet(root, out, group) -> list:
    """Draw one sheet of up to 6 shots into `out`: a row per shot (its picture, or its three frames, each >= 640 px
    wide), the plan line printed to the right. Returns each shot's tile {index, x, y, w, h[, frames]}."""
    from PIL import Image, ImageDraw
    rows = []
    for e, paths in group:
        ims = []
        for p in paths:
            with Image.open(p) as im:
                im.load()
                ims.append(_fit(im, TILE_MIN_W))
        rows.append((e, ims))
    most = max(len(ims) for _, ims in rows)
    text_x = PAD + most * TILE_MIN_W + (most - 1) * PAD + PAD
    heights = [max(im.height for im in ims) for _, ims in rows]
    width = text_x + TEXT_W + PAD
    height = PAD + sum(h + PAD for h in heights)
    sheet = Image.new("RGB", (width, height), (24, 24, 24))
    draw, font = ImageDraw.Draw(sheet), _font()
    tiles, y = [], PAD
    for i, ((e, ims), h) in enumerate(zip(rows, heights)):
        x, frames = PAD, []
        for im in ims:
            sheet.paste(im, (x, y))
            frames.append({"x": x, "y": y, "w": im.width, "h": im.height})
            x += im.width + PAD
        tile = {"index": i, "x": PAD, "y": y, "w": x - PAD - PAD, "h": h}
        if e.get("kind") == "clip":
            tile["frames"] = frames
        tiles.append(tile)
        ty = y
        for line in _lines(e):
            draw.text((text_x, ty), line, fill=(235, 235, 235), font=font)
            ty += FONT_PX + 5
        y += h + PAD
    out.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out, "JPEG", quality=90)
    return tiles


def write_requests(root, job_id: str, shots: list) -> list:
    """Write the sheets and `quality/shots/review-request-<job>-<k>.json` for the shots of `job_id` that have no
    matching review yet, in batches of at most 36 (6 sheets of 6). `shots`: [{key, take (a take's end key, else None),
    kind "still"|"clip", media [image paths: the still, or the take's frames at 10/50/90 %], media_sha256, plan_line
    {subject, framing, layer, motion, bible_refs, fidelity}, motion_sheet? (a take's motion contact sheet), frames_at?}].
    Always (re)writes the index, so a job whose shots all reuse earlier reviews is requested with 0 batches. Returns
    the request files."""
    root = Path(root)
    todo = []
    for s in shots:
        sha = plan_line_sha256(s["plan_line"])
        if find_review(root, s["key"], s.get("take"), s["media_sha256"], sha) is None:
            todo.append((s, sha))
    batches = [todo[i:i + SHOTS_PER_BATCH] for i in range(0, len(todo), SHOTS_PER_BATCH)]
    written = []
    for k, batch in enumerate(batches, 1):
        entries, sheets = [], []
        for si, start in enumerate(range(0, len(batch), SHOTS_PER_SHEET), 1):
            group = batch[start:start + SHOTS_PER_SHEET]
            sheet = _sheet_path(root, job_id, k, si)
            part = [({"key": s["key"], "take": s.get("take"), "kind": s.get("kind", "still"), "plan_line": s["plan_line"],
                      "frames_at": s.get("frames_at")}, s["media"]) for s, _ in group]
            tiles = _draw_sheet(root, sheet, part)
            sheets.append(_rel(root, sheet))
            for (s, sha), tile in zip(group, tiles):
                entries.append({"key": s["key"], "take": s.get("take"), "kind": s.get("kind", "still"),
                                "media_sha256": s["media_sha256"], "plan_line_sha256": sha,
                                "plan_line": {f: s["plan_line"].get(f) for f in PLAN_FIELDS},
                                "sheet": _rel(root, sheet), "tile": tile,
                                **({"frames_at": s["frames_at"]} if s.get("frames_at") else {}),
                                **({"motion_sheet": _rel(root, s["motion_sheet"])} if s.get("motion_sheet") else {})})
        doc = {"schema": REQUEST_SCHEMA, "job_id": job_id, "batch": k, "batches": len(batches), "sheets": sheets,
               "shots": entries}
        path = request_path(root, job_id, k)
        path.write_text(json.dumps(doc, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
        written.append(path)
    shots_dir(root).mkdir(parents=True, exist_ok=True)
    index_path(root, job_id).write_text(json.dumps(
        {"schema": INDEX_SCHEMA, "job_id": job_id, "batches": len(batches),
         "files": [_rel(root, p) for p in written], "shots": len(todo)}, indent=1) + "\n", encoding="utf-8")
    return written


# ------------------------------------------------------------------------------------------------ the record
def _valid_entry(e) -> bool:
    return (isinstance(e, dict) and isinstance(e.get("key"), str) and isinstance(e.get("media_sha256"), str)
            and isinstance(e.get("plan_line_sha256"), str) and e.get("adherence") in ADHERENCE
            and e.get("period") in PERIOD and e.get("hands") in HANDS + (None,) and isinstance(e.get("hook"), bool)
            and isinstance(e.get("notes", ""), str))


def _valid_record(doc) -> bool:
    return (isinstance(doc, dict) and doc.get("schema") == REVIEW_SCHEMA and doc.get("reviewer") == REVIEWER
            and isinstance(doc.get("shots"), list))


def read_review(root, job_id, k):
    """The record root wrote for batch `k` of `job_id`, with only the entries whose key, take, media and plan-line
    hashes equal the request's (a stale entry is ignored: that shot is asked for again); None when there is no readable
    record by root's session."""
    doc = _read(review_path(root, job_id, k))
    if not _valid_record(doc):
        return None
    req = _read(request_path(root, job_id, k))
    wanted = {_ident(e) for e in (req or {}).get("shots") or []}
    return {**{f: doc.get(f) for f in ("reviewer", "model", "at", "job_id", "batch")},
            "shots": [e for e in doc["shots"] if _valid_entry(e) and _ident(e) in wanted]}


def requested(root, job_id) -> bool:
    """Has the request for this job been written (even with 0 batches)?"""
    doc = _read(index_path(root, job_id))
    return bool(doc) and doc.get("schema") == INDEX_SCHEMA


def pending(root, job_id) -> list:
    """The batches of `job_id` whose request has no matching review record (every request entry matched), 1-based; []
    when nothing was requested yet (see `requested`)."""
    idx = _read(index_path(root, job_id))
    if not idx or idx.get("schema") != INDEX_SCHEMA:
        return []
    out = []
    for k in range(1, int(idx.get("batches") or 0) + 1):
        req = _read(request_path(root, job_id, k))
        got = read_review(root, job_id, k)
        want = {_ident(e) for e in (req or {}).get("shots") or []}
        if req is None or got is None or not want <= {_ident(e) for e in got["shots"]}:
            out.append(k)
    return out


def find_review(root, key, take, media_sha256, plan_sha256):
    """The review entry of a shot with exactly this media and plan line, from any record root wrote (a later job or
    the cut reuses it), else None."""
    want = (key, take, media_sha256, plan_sha256)
    for p in sorted(shots_dir(root).glob("review-*.json")) if shots_dir(root).is_dir() else []:
        doc = _read(p)
        if not _valid_record(doc):
            continue
        for e in doc["shots"]:
            if _valid_entry(e) and _ident(e) == want:
                return {**e, "reviewed_by": doc.get("reviewer"), "model": doc.get("model"), "at": doc.get("at"),
                        "record": p.name}
    return None


def request_files(root, job_id) -> list:
    """The request files of `job_id` (root-relative), for orchestrate's summary."""
    idx = _read(index_path(root, job_id)) or {}
    return list(idx.get("files") or [])
