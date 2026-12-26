"""`eav film-check --stage picture|clip|handoff|assembly|master`: the deterministic checks of the lessons registry, run at
each stage of a film (owner, 23 December 2026, OWNER_AMENDMENTS_20261223 section AZ: continuous checks and learning).

A check is a gated lesson of references/lessons-registry.json whose gate is `filmcheck.<name>` and whose `stages` names
the stage. This module holds the checks; the registry says where each runs and which lesson it comes from. A check whose
inputs are not given is printed as NOT RUN and proves nothing. A pass is about the files' bytes, names and counts only:
it is no picture review and no acceptance (references/review-brief-by-stage.md is what a reviewer is given).

Manifests read by the checks: `{"assets": [{id, clip: {file, sha256, bytes, frames, slot_frames}, head, tail, j_in, j_out}]}`
(the direction lane's hand-offs) or `{"rows": [{shot, folder, file, sha256, bytes, frames}]}` (the Earth inputs).

Exit 0 every check that ran passed, 1 a check failed, 2 nothing ran or an input cannot be read. Reads only; no network."""
import hashlib
import json
import re
import subprocess
from pathlib import Path

STAGES = ("picture", "clip", "handoff", "assembly", "master")
_HEX64 = re.compile(r"[0-9a-f]{64}")


def _sha(path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def rows_of(manifest) -> list:
    """One flat row per clip of a manifest file. ValueError when it lists none."""
    doc = json.loads(Path(manifest).read_text(encoding="utf-8"))
    items = (doc.get("assets") or doc.get("rows")) if isinstance(doc, dict) else None
    if not items:
        raise ValueError(f"{manifest}: no assets[] or rows[] to check")
    out = []
    for i, a in enumerate(items):
        c = a.get("clip") if isinstance(a.get("clip"), dict) else a
        if not isinstance(c.get("file"), str):
            raise ValueError(f"{manifest}: entry {i} names no clip file")
        out.append({"id": a.get("id") or f"shot {a.get('shot', i)}", "file": c["file"], "folder": a.get("folder") or "",
                    "sha256": c.get("sha256"), "bytes": c.get("bytes"), "frames": c.get("frames"),
                    "slot": c.get("slot_frames"), "head": a.get("head"), "tail": a.get("tail"),
                    "j_in": a.get("j_in"), "j_out": a.get("j_out"), "manifest": str(manifest),
                    "shot": a.get("shot"), "accepted_by": a.get("accepted_by"),
                    "replaces": (a.get("replaces") or {}).get("sha256") if isinstance(a.get("replaces"), dict) else None})
    return out


def _rows(a) -> list:
    return [r for m in a["manifest"] for r in rows_of(m)]


def _find(row, roots) -> Path | None:
    name = Path(row["file"])
    for root in roots or [Path(row["manifest"]).parent]:
        for p in (Path(root) / row["folder"] / name, Path(root) / name, Path(root) / name.name):
            if p.is_file():
                return p
    return None


def _frames(path) -> int | None:
    """Decoded video frames, or None when ffprobe cannot count them."""
    try:
        r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-count_frames", "-show_entries",
                            "stream=nb_read_frames", "-of", "csv=p=0", str(path)], capture_output=True, text=True)
        return int(r.stdout.strip().strip(","))
    except (OSError, ValueError):
        return None


# Each check returns (problems, what was checked), or None when its inputs are not given.

def handoff_match(a):
    """Every file of a hand-off is there with its recorded sha256, size and frame count, and frames = slot + handles."""
    if not a["manifest"]:
        return None
    bad, rows, uncounted = [], _rows(a), 0
    for r in rows:
        slot, head, tail = r["slot"], r["head"], r["tail"]
        if None not in (slot, r["j_in"], r["j_out"]) and slot != r["j_out"] - r["j_in"] + 1:
            bad.append(f"{r['id']}: slot {slot} is not frames {r['j_in']} to {r['j_out']}")
        if slot is not None and (head is None or tail is None or r["frames"] != slot + head + tail):
            bad.append(f"{r['id']}: recorded frames {r['frames']} is not slot {slot} + head {head} + tail {tail}")
        p = _find(r, a["media_root"])
        if p is None:
            bad.append(f"{r['id']}: {r['file']} is not on this machine: unverified")
            continue
        if _sha(p) != r["sha256"]:
            bad.append(f"{r['id']}: {p.name} is not the recorded sha256")
        if r["bytes"] is not None and p.stat().st_size != r["bytes"]:
            bad.append(f"{r['id']}: {p.name} is {p.stat().st_size} bytes, recorded {r['bytes']}")
        if r["frames"] is None:
            uncounted += 1
        elif (got := _frames(p)) != r["frames"]:
            bad.append(f"{r['id']}: {p.name} decodes to {got} frames, recorded {r['frames']}")
    note = f"; {uncounted} record no frame count, so theirs was not compared" if uncounted else ""
    return bad, f"{len(rows)} clip(s){note}"


def accept_hash(a):
    """Every clip taken as accepted has its full sha256 written in one of the review records given. This binds the
    review to the bytes; it does not read the verdict."""
    if not (a["manifest"] and a["review"]):
        return None
    named = {h for f in a["review"] for h in _HEX64.findall(Path(f).read_text(encoding="utf-8").lower())}
    rows = _rows(a)
    bad = [f"{r['id']}: no review given names sha256 {str(r['sha256'])[:12]}... of {r['file']} in full"
           for r in rows if str(r["sha256"]).lower() not in named]
    return bad, f"{len(rows)} clip(s) against {len(a['review'])} review(s)"


def set_complete(a):
    """A matched set is laid with all its members or none of them, and no withdrawn file is laid.
    The set file: {"sets": [{"name", "members": [sha256], "withdrawn": [sha256]}]}; what is laid: {"laid": [sha256]} or
    a manifest."""
    if not (a["set"] and a["laid"]):
        return None
    laid = set()
    for f in a["laid"]:
        doc = json.loads(Path(f).read_text(encoding="utf-8"))
        got = doc["laid"] if isinstance(doc, dict) and "laid" in doc else [r["sha256"] for r in rows_of(f)]
        laid |= {str(h).lower() for h in got}
    bad, sets = [], []
    for f in a["set"]:
        sets += json.loads(Path(f).read_text(encoding="utf-8")).get("sets") or []
    if not sets:
        raise ValueError("the set file names no sets[]")
    for s in sets:
        members = [m.lower() for m in s.get("members") or []]
        if not members:
            raise ValueError(f"set {s.get('name')}: no members")
        missing = [m for m in members if m not in laid]
        if missing and len(missing) < len(members):
            bad.append(f"set {s.get('name')}: {len(members) - len(missing)} of {len(members)} laid; missing "
                       + ", ".join(m[:12] for m in missing))
        bad += [f"set {s.get('name')}: withdrawn file {w[:12]} is laid"
                for w in s.get("withdrawn") or [] if w.lower() in laid]
    return bad, f"{len(sets)} set(s)"


def plan_name(a):
    """Every clip's file name is one the assembler's own SHOT_FILE pattern finds (read from the plan file given)."""
    if not (a["manifest"] and a["plan"]):
        return None
    m = re.search(r'^SHOT_FILE = re\.compile\(r"(.+?)"\)', Path(a["plan"]).read_text(encoding="utf-8"), re.M)
    if not m:
        raise ValueError(f"{a['plan']}: no SHOT_FILE = re.compile(r\"...\") line")
    pattern, rows = re.compile(m.group(1)), _rows(a)
    bad = [f"{r['id']}: the assembler does not find {Path(r['file']).name}" for r in rows
           if not pattern.match(Path(r["file"]).name)]
    return bad, f"{len(rows)} name(s) against {pattern.pattern}"


def edit_current(a):
    """The edit list takes, for every shot, the newest accepted clip: a row with `accepted_by` that no other accepted
    row replaces (`replaces.sha256`, read from any row of the same clip). An accepted replacement that is not used
    fails, and so do two accepted clips of one shot with no record of which replaces which."""
    if not (a["manifest"] and a["edl"]):
        return None
    rows = [r for r in _rows(a) if r["shot"] is not None]
    accepted, older = {}, {}
    for r in rows:
        if r["replaces"]:
            older.setdefault(r["sha256"], set()).add(r["replaces"])
        if r["accepted_by"]:
            accepted.setdefault(r["shot"], set()).add(r["sha256"])
    if not accepted:
        raise ValueError("no manifest given has a row with shot and accepted_by")
    used = {s["shot"]: (s.get("source") or {}).get("sha256")
            for s in json.loads(Path(a["edl"]).read_text(encoding="utf-8"))["shots"]}
    bad = []
    for shot, shas in sorted(accepted.items()):
        replaced, queue = set(), [o for h in shas for o in older.get(h, ())]
        while queue:                                  # a replacement of a replacement supersedes both
            h = queue.pop()
            if h not in replaced:
                replaced.add(h)
                queue += older.get(h, ())
        newest = shas - replaced
        took = str(used.get(shot))[:12]
        names = ", ".join(sorted(h[:12] for h in newest)) or "none (the records replace each other)"
        if len(newest) != 1:
            bad.append(f"shot {shot}: not one newest accepted clip: {names}; the edit list takes {took}")
        elif used.get(shot) not in newest:
            bad.append(f"shot {shot}: the edit list takes {took}, the newest accepted clip is {names}")
    return bad, f"{len(accepted)} shot(s) with an accepted row"


def paint_box(a):
    """A repaint changes no pixel outside its declared box or boxes (x0,y0,x1,y1; right and bottom edge excluded)."""
    if not (a["source"] and a["painted"] and a["box"]):
        return None
    import numpy as np
    from PIL import Image
    before, after = (np.asarray(Image.open(a[k]).convert("RGBA")) for k in ("source", "painted"))
    if before.shape != after.shape:
        return [f"the painted still is {after.shape[1]}x{after.shape[0]}, the source {before.shape[1]}x{before.shape[0]}"], "1 still"
    changed = (before != after).any(axis=2)
    for text in a["box"]:
        x0, y0, x1, y1 = (int(v) for v in text.split(","))
        if not (0 <= x0 < x1 <= before.shape[1] and 0 <= y0 < y1 <= before.shape[0]):
            raise ValueError(f"box {text} is not x0,y0,x1,y1 inside the picture")
        changed[y0:y1, x0:x1] = False
    if not changed.any():
        return [], f"{len(a['box'])} box(es)"
    ys, xs = changed.nonzero()
    return [f"{int(changed.sum())} pixel(s) changed outside the declared box(es), within "
            f"{xs.min()},{ys.min()},{xs.max() + 1},{ys.max() + 1}"], f"{len(a['box'])} box(es)"


# The watermark detector: an outlined shape of glyph size. Chosen on Earth V10 (1920x1080), where these values
# flagged the 16 shots listed by eye and no other; that is the film it was tuned on, not a held-out proof.
TEXT_STEP = 80          # luma step between neighbouring pixels that counts as a drawn edge
GLYPH_H = (12, 70)      # height of an edge shape at 1920 wide
GLYPH_W = (4, 365)      # wide enough for a joined Bengali word
GLYPHS = 2              # shapes under the mark before a frame counts as text
PAD = 64                # context round the mark so a glyph on its edge keeps its shape


def glyphs_under(grey, rect) -> int:
    """How many glyph-sized edge shapes of a greyscale crop reach into rect (x0, y0, x1, y1)."""
    import cv2  # in requirements-touchup; scipy is not a dependency of this toolkit
    import numpy as np
    a = grey.astype(np.int16)
    edge = np.zeros(a.shape, bool)
    dx, dy = np.abs(np.diff(a, axis=1)) > TEXT_STEP, np.abs(np.diff(a, axis=0)) > TEXT_STEP
    edge[:, 1:] |= dx
    edge[:, :-1] |= dx
    edge[1:, :] |= dy
    edge[:-1, :] |= dy
    if edge.sum() < 20:
        return 0
    x0, y0, x1, y1 = rect
    stats = cv2.connectedComponentsWithStats(edge.astype(np.uint8), connectivity=8)[2][1:]  # row 0 is the background
    return sum(1 for x, y, w, h, _ in stats.tolist()
               if GLYPH_H[0] <= h <= GLYPH_H[1] and GLYPH_W[0] <= w <= GLYPH_W[1]
               and x + w > x0 and x < x1 and y + h > y0 and y < y1)


def _watermark():
    import importlib.util
    spec = importlib.util.spec_from_file_location("eav_watermark",
                                                  Path(__file__).resolve().parents[1] / "scripts" / "watermark.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _text_frames(path, off) -> tuple:
    """(frames read, frame numbers with text under the mark, ranges of `off` left out of the test)."""
    import numpy as np
    wm = _watermark()
    try:
        r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height",
                            "-of", "csv=p=0", str(path)], capture_output=True, text=True)
        w, h = (int(v) for v in r.stdout.strip().strip(",").split(",")[:2])
    except (OSError, ValueError):
        raise ValueError(f"{path}: no video stream to read")
    W, H = 1920, wm.even(h * 1920 / w)
    lw, lh, x, y, _ = wm.layout(W, H)
    cx, cy = max(0, x - PAD), max(0, y - PAD)
    cw, ch = min(W, x + lw + PAD) - cx, min(H, y + lh + PAD) - cy
    rect = (x - cx, y - cy, x - cx + lw, y - cy + lh)
    scale = "" if (w, h) == (W, H) else f"scale={W}:{H},"
    p = subprocess.Popen(["ffmpeg", "-nostdin", "-v", "error", "-i", str(path), "-map", "0:v:0", "-vf",
                          f"{scale}crop={cw}:{ch}:{cx}:{cy},format=gray", "-fps_mode", "passthrough",
                          "-f", "rawvideo", "-"], stdout=subprocess.PIPE)
    n, hits, last, found = 0, [], None, False
    while len(raw := p.stdout.read(cw * ch)) == cw * ch:
        if not any(a <= n <= b for a, b in off):
            if raw != last:                     # an unchanged picture keeps its answer
                last, found = raw, glyphs_under(np.frombuffer(raw, np.uint8).reshape(ch, cw), rect) >= GLYPHS
            if found:
                hits.append(n)
        n += 1
    p.stdout.close()
    if p.wait() or not n:
        raise ValueError(f"{path}: ffmpeg could not read its frames")
    return n, hits


def _runs(frames, gap=12) -> list:
    out = []
    for f in frames:
        if out and f - out[-1][1] <= gap:
            out[-1][1] = f
        else:
            out.append([f, f])
    return out


def watermark_clear(a):
    """No on-screen text under the logo watermark, in any frame of the UNwatermarked picture (bookends.md, mandatory).
    Frames named in `mark_off` carry no mark and are not tested. A finding is a candidate for eyes, and a pass is not
    proof: faint, fading, low-contrast or very small text is missed."""
    if not a["picture"]:
        return None
    wm = _watermark()
    off = [r for text in a["mark_off"] or [] for r in wm.parse_ranges(text)]
    if off and len(a["picture"]) > 1:
        raise ValueError("mark-off frame numbers belong to one picture: give one --picture")
    bad, total = [], 0
    for path in a["picture"]:
        n, hits = _text_frames(path, off)
        total += n
        for first, last in _runs(hits):
            bad.append(f"{Path(path).name}: text or lettering under the mark, frames {first}-{last} "
                       f"(seconds {first / 24:.1f}-{(last + 1) / 24:.1f} at 24 fps)")
        if hits:
            ranges = ",".join(f"{max(0, f - 12)}-{min(n - 1, l + 12)}" for f, l in _runs(hits, 24))
            bad.append(f"{Path(path).name}: move the text or framing; if it cannot move, leave the mark off "
                       f"(watermark.py --off-frames {ranges}) after looking at each range")
    note = f", {sum(b - f + 1 for f, b in off)} with the mark off" if off else ""
    return bad, f"{total} frame(s) of {len(a['picture'])} picture(s){note}"


QUIET_DB, QUIET_S = -60, 1.0


def quiet_gaps(a):
    """No stretch of a master's sound stays under -60 dB for a second or more (Earth v1: 2.06 s of near silence before
    the end music). A pause that is meant is shorter, or keeps its bed under it."""
    if not a["master"]:
        return None
    bad = []
    for path in a["master"]:
        r = subprocess.run(["ffmpeg", "-nostdin", "-hide_banner", "-i", str(path), "-map", "0:a:0", "-vn", "-af",
                            f"silencedetect=noise={QUIET_DB}dB:duration={QUIET_S}", "-f", "null", "-"],
                           capture_output=True, text=True)
        if r.returncode:
            raise ValueError(f"{path}: ffmpeg could not read its sound")
        starts = [float(v) for v in re.findall(r"silence_start: (-?[0-9.]+)", r.stderr)]
        ends = [float(v) for v in re.findall(r"silence_end: (-?[0-9.]+)", r.stderr)]
        for i, t in enumerate(starts):
            until = f"{ends[i]:.2f} s ({ends[i] - t:.2f} s)" if i < len(ends) else "the end"
            bad.append(f"{Path(path).name}: under {QUIET_DB} dB from {t:.2f} s to {until}")
    return bad, f"{len(a['master'])} master(s)"


def _pairs(node):
    """Every {file, sha256} object anywhere in a record."""
    if isinstance(node, dict):
        if isinstance(node.get("file"), str) and isinstance(node.get("sha256"), str):
            yield node["file"], node["sha256"].lower()
        node = list(node.values())
    if isinstance(node, list):
        for v in node:
            yield from _pairs(v)


def record_files(a):
    """A record that lists files by sha256 (a thumbnail or release-pack record) matches the files, and its
    `master_sha256` is the master given (Earth v1: every recorded thumbnail hash differed and the master was older)."""
    if not a["record"]:
        return None
    bad, n, unbound = [], 0, 0
    for rec in a["record"]:
        doc = json.loads(Path(rec).read_text(encoding="utf-8"))
        pairs = list(_pairs(doc))
        if not pairs:
            raise ValueError(f"{rec}: lists no file with a sha256")
        roots = [Path(r) for r in a["media_root"] or []] or list(Path(rec).resolve().parents)[:4]
        for name, sha in pairs:
            n += 1
            p = next((r / name for r in roots if (r / name).is_file()), None)
            if p is None:
                bad.append(f"{Path(rec).name}: {name} is not on this machine: unverified")
            elif _sha(p) != sha:
                bad.append(f"{Path(rec).name}: {name} is not the recorded sha256")
        named = doc.get("master_sha256") if isinstance(doc, dict) else None
        if named and a["master"]:
            if named.lower() not in {_sha(m) for m in a["master"]}:
                bad.append(f"{Path(rec).name}: its master_sha256 {named[:12]}... is not the master given")
        elif named:
            unbound += 1
    note = f"; {unbound} name a master that was not given, so it was not compared" if unbound else ""
    return bad, f"{n} listed file(s){note}"


_TEXT_KEYS = ("text", "case_tag", "caption", "label", "title", "strings", "lines")
_BARE_UNIT = re.compile(r"(?<![\w.,])[-+\u2212]?\d[\d,.]*\s*[CNSEW](?![\w\u00b0'-])")


def _screen(node, wanted=False):
    if isinstance(node, str):
        if wanted:
            yield node
    elif isinstance(node, dict):
        for k, v in node.items():
            yield from _screen(v, wanted or k in _TEXT_KEYS)
    elif isinstance(node, list):
        for v in node:
            yield from _screen(v, wanted)


def screen_text(a):
    """On-screen strings: no number followed by a bare C, N, S, E or W ("-178 C", "5 N"), and "per cent" and "percent"
    are not both used. Read from a text file (one string a line), a JSON list, or the text, caption, label, title,
    case_tag, strings and lines values of a JSON spec. It reads the strings given, not the picture: a word drawn only
    in code is not seen."""
    if not a["strings"]:
        return None
    found = []
    for f in a["strings"]:
        raw = Path(f).read_text(encoding="utf-8")
        if str(f).endswith(".json"):
            doc = json.loads(raw)
            found += [(f, t) for t in _screen(doc, isinstance(doc, list))]
        else:
            found += [(f, t) for t in raw.splitlines() if t.strip()]
    if not found:
        raise ValueError("no on-screen string found in the files given")
    bad = [f"{Path(f).name}: a unit letter without its sign in {t!r}" for f, t in found if _BARE_UNIT.search(t)]
    spaced = [t for _, t in found if re.search(r"\bper cent\b", t, re.I)]
    joined = [t for _, t in found if re.search(r"\bpercent\b", t, re.I)]
    if spaced and joined:
        bad.append(f"both spellings on screen: {spaced[0]!r} and {joined[0]!r}")
    return bad, f"{len(found)} string(s) of {len(a['strings'])} file(s)"


_DATED = re.compile(r"\b(20\d\d-\d\d-\d\d|\d{1,2} (January|February|March|April|May|June|July|August|September|"
                    r"October|November|December) 20\d\d)")
HASHED_BYTES = 64 << 20     # larger files (masters, clips) are not what a rights note quotes


def _outside_notes(node):
    if isinstance(node, dict):
        node = [v for k, v in node.items() if k != "notes"]
    if isinstance(node, list):
        for v in node:
            yield from _outside_notes(v)
    elif isinstance(node, str):
        yield from _HEX64.findall(node.lower())


def rights_rows(a):
    """Every row of a rights ledger carries a date somewhere, and a sha256 written in a row's notes is one some row
    records or a file under the title root has (--media-root, default the folder above the ledger's). Earth v1: one
    undated row and one note quoting a digest of no file. A digest of a superseded file kept for history also shows:
    read each finding."""
    if not a["rights"]:
        return None
    bad, n = [], 0
    for f in a["rights"]:
        rows = json.loads(Path(f).read_text(encoding="utf-8")).get("assets")
        if not rows:
            raise ValueError(f"{f}: no assets[] to check")
        n += len(rows)
        bad += [f"{r.get('id')}: no date anywhere in the row" for r in rows
                if not _DATED.search(json.dumps(r, ensure_ascii=False))]
        known = set(_outside_notes(rows))
        loose = [(r.get("id"), h) for r in rows for h in sorted(set(_HEX64.findall(json.dumps(r.get("notes", "")).lower())))
                 if h not in known]
        if loose:
            for root in a["media_root"] or [Path(f).resolve().parent.parent]:
                for p in Path(root).rglob("*"):
                    if p.is_file() and p.stat().st_size <= HASHED_BYTES:
                        known.add(_sha(p))
        bad += [f"{rid}: its notes name sha256 {h[:12]}..., which no row records and no file found has"
                for rid, h in loose if h not in known]
    return bad, f"{n} row(s)"


def baseline_intact(a):
    """Every file a registered version names still has its sha256 (prove/versions.json): run after any later build, which
    belongs in a directory of its own. Paths are read from the title root, the folder above the versions file's."""
    if not a["versions"]:
        return None
    bad, n = [], 0
    for f in a["versions"]:
        versions = json.loads(Path(f).read_text(encoding="utf-8")).get("versions")
        if not versions:
            raise ValueError(f"{f}: no versions[] to check")
        roots = [Path(r) for r in a["media_root"] or []] or [Path(f).resolve().parent.parent]
        for v in versions:
            pins = [(v.get("film_path"), v.get("film_sha256"))]
            pins += [(m.get("path"), m.get("sha256")) for m in v.get("manifest") or []]
            for name, sha in pins:
                if not (name and sha):
                    continue
                n += 1
                p = next((r / name for r in roots if (r / name).is_file()), None)
                if p is None:
                    bad.append(f"{v.get('version')}: {name} is not on this machine: unverified")
                elif _sha(p) != sha.lower():
                    bad.append(f"{v.get('version')}: {name} is no longer the registered file")
    return bad, f"{n} pinned file(s)"


def inputs_rights_cleared(a):
    """Every file a render or a mix reads (--input) is cleared for commercial use in the title's rights record
    (--rights), and so is everything it was made from (eav/rightsintake.py)."""
    if not (a["rights"] and a["input"]):
        return None            # required (LR-047): run() fails a picture or assembly stage that does not give both
    from . import rightsintake
    rows = [r for f in a["rights"] for r in rightsintake.rows_in(f)]
    return rightsintake.problems(rows, a["input"]), f"{len(a['input'])} input file(s)"


INPUTS = ("input", "manifest", "edl", "media_root", "review", "set", "laid", "plan", "source", "painted", "box",
          "picture", "mark_off", "master", "record", "strings", "rights", "versions")


def registered(stage, doc=None) -> list:
    """(lesson entry, check function) for every gated film check of this stage, from the lessons registry."""
    from . import lessons_registry
    doc = doc if doc is not None else lessons_registry.load()
    return [(e, globals()[e["gate"]["ref"].partition(".")[2]]) for e in doc["lessons"]
            if e.get("status") == "gated" and str((e.get("gate") or {}).get("ref")).startswith("filmcheck.")
            and stage in (e.get("stages") or [])]


def run(stage, **inputs) -> tuple:
    """(exit code, report lines)."""
    a = {k: inputs.get(k) for k in INPUTS}
    lines, ran, failed = [], 0, 0
    for entry, check in registered(stage):
        who = f"{check.__name__} ({entry['id']}: {entry['title']})"
        got = check(a)
        if got is None and entry.get("required"):
            got = ([f"required at this stage: not run without its inputs"], "nothing was given")
        if got is None:
            lines.append(f"NOT RUN  {who}: its inputs were not given")
            continue
        bad, what = got
        ran += 1
        failed += bool(bad)
        lines.append(f"{'FAIL' if bad else 'PASS'}  {who}: {what}")
        lines += [f"  - {p}" for p in bad]
    lines.append(f"film-check {stage}: {ran} ran, {failed} failed. Give the reviewer the {stage} brief "
                 f"(references/review-brief-by-stage.md).")
    return (1 if failed else 0 if ran else 2), lines


def cmd_film_check(args) -> int:
    rc, lines = run(args.stage, **{k: getattr(args, k) for k in INPUTS})
    print("\n".join(lines))
    return rc
