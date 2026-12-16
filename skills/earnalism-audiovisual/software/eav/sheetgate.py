"""The sheet gate: the hands and faces checks of a reference candidate, run locally on the CPU (16 Dec 2026).

Why. The check line (eav/checkline.py) reads its `hands` and `faces` rows from `<stem>.gate.json` beside a candidate,
and only the stills notebook (templates/stills_cell.py.txt, the gate cell) writes that file, on a GPU, with OWLv2
person boxes. A sheets job, a reference edit and a reference touch-up never get one, so both rows were `unreviewed` on
every reference candidate ever checked, no candidate was ever `clean`, and `refpipe-freeze` (which freezes only a
clean candidate) had never frozen a reference. This module writes that file for reference candidates:

    gate-candidates --root R --job J [--models DIR] [--dry-run]

What it judges, per candidate, with MediaPipe's face and hand landmarkers (the two files the notebook loads), on the
whole frame and on overlapping tiles enlarged twice (a figure on a sheet is small: on the whole frame alone the face
model found a face on 3 of 141 real candidates):

  a location plate (plate-<location>-<tod>)   shows no person. Any face or hand found is a certain fail; none found
                                              is a pass.
  an anchor sheet (anchor-<who>-<state>)      shows its character, once, in several views or as a group, so there is
                                              no upper bound on faces. A frontal face without two open eyes is a
                                              fail (the notebook's rule). No face found, no hand found, or a hand
                                              outside the figure of every face found, is "could not be judged"
                                              (needs_review, which the check line reads as unreviewed): the gate
                                              never calls a sheet passed because it saw nothing on it.

What it cannot judge, and says so instead of passing:
  - whether a hand is detached. The notebook compares a wrist with OWLv2's person and arm boxes; there is no such box
    here, so a hand is "attached" only when its wrist lies in the figure of a face that was found (FIGURE: the face
    box grown to a body), and otherwise it could not be judged. `hands_detached` is therefore always false here.
  - fingers. A landmarker gives 21 points for any hand: fused or extra fingers are the still reviewer's.
  - a face or figure it does not find. On the reviewed candidates of 16 Dec 2026 it found 4 of the 9 plates on which
    the reviewer recorded a person or a face (references/calibration/sheet-gate-backtest-20261216.json).

Never a pass for a check that did not run. A model file that is missing or is not the pinned file, MediaPipe (or its
system libraries) not importable, or a model that raises on a picture, makes that check "did not run": the verdict
carries `face check did not run: <why>` or `hand check did not run: <why>` (the notes the check line and `pick` already
read), and when neither check can run nothing is written at all. The verdict records the picture's sha256
(`image_sha256`); the check line does not read a verdict of another picture.

The weights are never downloaded here. They are located in `--models DIR`, else in the directory named by the
environment variable EAV_SHEETGATE_MODELS, under their plain names, and verified by sha256 against MODELS.

The verdict file is the notebook's {eyes, hands_detached, anachronisms, anchor_similarity, pass, needs_review, notes}
plus {schema, subject, image_sha256, faces, hands, checks, models, detection}. The period and anchor-similarity checks
are not part of this gate and are not claimed: `anachronisms` is empty and `anchor_similarity` null, as for a still
without them, and no "did not run" note is written for a check that was never intended.
"""
import hashlib
import json
import os
import tempfile
from pathlib import Path

import numpy as np

from . import checkline

SCHEMA = "eav.sheet-gate/1"
MODELS_ENV = "EAV_SHEETGATE_MODELS"
# The two MediaPipe task files of the stills notebook's gate cell (GATE_MODELS, Apache-2.0), pinned by the sha256 of
# the files downloaded from these URLs on 16 Dec 2026. A file with another sha256 is not loaded.
MODELS = {
    "face_landmarker": {
        "file": "face_landmarker.task", "licence": "apache-2.0",
        "sha256": "64184e229b263107bc2b804c6625db1341ff2bb731874b0bcc2fe6544e0bc9ff",
        "url": "https://storage.googleapis.com/mediapipe-models/face_landmarker/face_landmarker/float16/1/"
               "face_landmarker.task"},
    "hand_landmarker": {
        "file": "hand_landmarker.task", "licence": "apache-2.0",
        "sha256": "fbc2a30080c3c557093b5ddfc334698132eb341044ccee322ccf8bcf3607cde1",
        "url": "https://storage.googleapis.com/mediapipe-models/hand_landmarker/hand_landmarker/float16/1/"
               "hand_landmarker.task"},
}
CHECK_MODEL = {"faces": "face_landmarker", "hands": "hand_landmarker"}
CHECK_NOTE = {"faces": "face check did not run: ", "hands": "hand check did not run: "}   # checkline's prefixes
MAX_FOUND = 6                    # num_faces and num_hands of one view, as in the notebook
EYE_OPEN_EAR = 0.15              # the notebook's GATE_EYE_OPEN_EAR
FRONTAL = (0.38, 0.62)           # the notebook's GATE_FRONTAL
TILE_GRIDS = (1, 2, 3)           # the whole frame, then 2 x 2 and 3 x 3 tiles
TILE_OVERLAP = 0.25              # neighbouring tiles share this share of a tile
TILE_UPSCALE = 2.0               # a tile is enlarged this much before detection
MERGE_IOU = 0.3                  # two boxes that overlap this much are one find
# The figure a found face belongs to, in face-box widths and heights around the face box: a standing adult is about
# ten face-box heights tall, and a reaching arm about four face-box widths from the centre line.
FIGURE = {"half_width": 4.0, "up": 2.0, "down": 9.0}
NO_FACE = "a character is expected but no face was detected"            # checkline.FACE_UNREVIEWED
HAND_UNJUDGED = "a hand could not be judged attached or detached"       # checkline.HAND_UNREVIEWED
PLATE_FAIL = "a location plate shows a person"

_EYES = ((33, 160, 158, 133, 153, 144), (362, 385, 387, 263, 373, 380))   # MediaPipe 478-point indices
_NOSE, _CHEEK_L, _CHEEK_R = 1, 234, 454


# ------------------------------------------------------------------------------------------------ the notebook's helpers
def _dist(a, b):
    return ((a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2) ** 0.5


def eye_aspect(lm, ids):
    p1, p2, p3, p4, p5, p6 = (lm[i] for i in ids)
    width = _dist(p1, p4)
    return (_dist(p2, p6) + _dist(p3, p5)) / (2 * width) if width > 0 else 0.0


def face_report(lm) -> dict:
    """{"eyes", "frontal"} of one face's pixel landmarks, as the stills notebook's face_report (a test keeps the two
    equal): eyes = eyes whose aspect ratio says open; frontal = the nose tip sits between FRONTAL of the way across
    the cheek edges."""
    eyes = sum(1 for ids in _EYES if eye_aspect(lm, ids) >= EYE_OPEN_EAR)
    span = lm[_CHEEK_R][0] - lm[_CHEEK_L][0]
    ratio = (lm[_NOSE][0] - lm[_CHEEK_L][0]) / span if span > 0 else 0.5
    return {"eyes": eyes, "frontal": FRONTAL[0] <= ratio <= FRONTAL[1]}


def synthetic_face(open_eyes, yaw) -> list:
    """The notebook's 478-point test face: cheeks 200 px apart, nose at `yaw` of the way across, open_eyes eyes open."""
    lm = [(0.0, 0.0)] * 478
    lm[_CHEEK_L], lm[_CHEEK_R], lm[_NOSE] = (100.0, 100.0), (300.0, 100.0), (100.0 + 200.0 * yaw, 120.0)
    for n, ids in enumerate(_EYES):
        h = 8.0 if n < open_eyes else 1.0
        x = 140.0 + 80.0 * n
        for i, (dx, dy) in zip(ids, ((0, 0), (10, -h), (30, -h), (40, 0), (30, h), (10, h))):
            lm[i] = (x + dx, 100.0 + dy)
    return lm


def _box(points) -> tuple:
    xs, ys = [p[0] for p in points], [p[1] for p in points]
    return (float(min(xs)), float(min(ys)), float(max(xs)), float(max(ys)))


def _iou(a, b) -> float:
    w = min(a[2], b[2]) - max(a[0], b[0])
    h = min(a[3], b[3]) - max(a[1], b[1])
    inter = max(0.0, w) * max(0.0, h)
    union = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - inter
    return inter / union if union > 0 else 0.0


def merge(found: list) -> list:
    """The finds ({"box": (x0, y0, x1, y1), ...}) with each later one that overlaps a kept one by MERGE_IOU dropped:
    the whole frame is searched first, so its find stands and a tile's second sighting of it does not count twice."""
    kept = []
    for f in found:
        if all(_iou(f["box"], k["box"]) < MERGE_IOU for k in kept):
            kept.append(f)
    return kept


def figure(face_box) -> tuple:
    """The figure of a found face: its face box grown by FIGURE (x0, y0, x1, y1)."""
    x0, y0, x1, y1 = face_box
    w, h, cx = x1 - x0, y1 - y0, (x0 + x1) / 2.0
    return (cx - FIGURE["half_width"] * w, y0 - FIGURE["up"] * h, cx + FIGURE["half_width"] * w,
            y1 + FIGURE["down"] * h)


# ------------------------------------------------------------------------------------------------ the weights
def models_dir(explicit=None):
    """The directory the two task files are read from: `explicit` (--models), else EAV_SHEETGATE_MODELS, else None."""
    if explicit:
        return Path(explicit)
    env = os.environ.get(MODELS_ENV)
    return Path(env) if env else None


def _sha(path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def locate(name: str, directory) -> tuple:
    """(path, "") of a pinned model file in `directory`, or (None, why): no directory named, the file missing, or a
    file whose sha256 is not the pinned one. Nothing is fetched."""
    m = MODELS[name]
    if directory is None:
        return None, (f"no model directory: pass --models DIR or set {MODELS_ENV} to the folder that holds "
                      f"{m['file']} (from {m['url']})")
    p = Path(directory) / m["file"]
    if not p.is_file():
        return None, f"{m['file']} is missing in {directory} (it is {m['url']}; this gate never downloads)"
    got = _sha(p)
    if got != m["sha256"]:
        return None, f"{p}: sha256 {got[:12]} is not the pinned {m['sha256'][:12]}: the file is not loaded"
    return p, ""


class MediaPipeBackend:
    """The two landmarkers, each loaded only from its pinned, verified file. `unavailable` is {check: why} for a check
    that cannot run here (the file, MediaPipe itself or a system library it needs); `models` {name: sha256} of what
    was loaded. `faces(rgb)` and `hands(rgb)` give the pixel landmarks of each find in one RGB uint8 array."""

    def __init__(self, directory=None):
        self.unavailable, self.models, self._run = {}, {}, {}
        paths = {}
        for check, name in CHECK_MODEL.items():
            p, why = locate(name, directory)
            if p is None:
                self.unavailable[check] = why
            else:
                paths[check] = p
        if not paths:
            return
        try:
            import mediapipe as mp
            from mediapipe.tasks import python as mpt
            from mediapipe.tasks.python import vision as mpv
        except Exception as e:   # not installed, or a system library it loads (libEGL) is absent: not run
            for check in paths:
                self.unavailable[check] = f"MediaPipe is not importable ({type(e).__name__}: {str(e)[:120]})"
            return
        self._mp = mp
        makers = {"faces": lambda base: mpv.FaceLandmarker.create_from_options(
                      mpv.FaceLandmarkerOptions(base_options=base, num_faces=MAX_FOUND)),
                  "hands": lambda base: mpv.HandLandmarker.create_from_options(
                      mpv.HandLandmarkerOptions(base_options=base, num_hands=MAX_FOUND))}
        for check, p in paths.items():
            try:
                self._run[check] = makers[check](mpt.BaseOptions(model_asset_path=str(p)))
                self.models[CHECK_MODEL[check]] = MODELS[CHECK_MODEL[check]]["sha256"]
            except Exception as e:
                self.unavailable[check] = f"{MODELS[CHECK_MODEL[check]]['file']} did not load ({type(e).__name__}: " \
                                          f"{str(e)[:120]})"

    def _points(self, check, rgb, field):
        h, w = rgb.shape[:2]
        image = self._mp.Image(image_format=self._mp.ImageFormat.SRGB, data=np.ascontiguousarray(rgb))
        return [[(p.x * w, p.y * h) for p in one] for one in getattr(self._run[check].detect(image), field)]

    def faces(self, rgb) -> list:
        return self._points("faces", rgb, "face_landmarks")

    def hands(self, rgb) -> list:
        return self._points("hands", rgb, "hand_landmarks")

    def close(self) -> None:
        """Release the landmarkers now (left to the interpreter's exit they print a shutdown error)."""
        for run in self._run.values():
            try:
                run.close()
            except Exception:
                pass
        self._run = {}


BACKEND_FACTORY = MediaPipeBackend   # BACKEND_FACTORY(models directory or None); tests inject a fake here


# ------------------------------------------------------------------------------------------------ detection
def views(rgb):
    """(array, x0, y0, scale) of every view searched: the whole frame as it is, then each grid of TILE_GRIDS as
    overlapping tiles enlarged by TILE_UPSCALE. A landmark found in a view at (x, y) is at (x / scale + x0,
    y / scale + y0) in the picture."""
    from PIL import Image
    h, w = rgb.shape[:2]
    for n in TILE_GRIDS:
        if n == 1:
            yield rgb, 0, 0, 1.0
            continue
        th, tw = int(round(h / (n - (n - 1) * TILE_OVERLAP))), int(round(w / (n - (n - 1) * TILE_OVERLAP)))
        for r in range(n):
            for c in range(n):
                y0, x0 = round(r * (h - th) / (n - 1)), round(c * (w - tw) / (n - 1))
                tile = Image.fromarray(rgb[y0:y0 + th, x0:x0 + tw]).resize(
                    (int(round(tw * TILE_UPSCALE)), int(round(th * TILE_UPSCALE))), Image.LANCZOS)
                yield np.asarray(tile), x0, y0, TILE_UPSCALE


def detect(backend, rgb) -> dict:
    """{"faces": [{"eyes", "frontal", "box"}] | None, "hands": [{"wrist", "box"}] | None, "errors": {check: why}} over
    every view, each find once. A check the backend cannot run, or that raised on this picture, is None with its
    reason in errors (an empty list is a valid result: the check ran and found nothing)."""
    errors = dict(getattr(backend, "unavailable", None) or {})
    found = {c: [] for c in CHECK_MODEL if c not in errors}
    for tile, x0, y0, scale in views(rgb):
        for check in list(found):
            try:
                for lm in (backend.faces if check == "faces" else backend.hands)(tile):
                    pts = [(x / scale + x0, y / scale + y0) for x, y in lm]
                    found[check].append({**face_report(pts), "box": _box(pts)} if check == "faces"
                                        else {"wrist": pts[0], "box": _box(pts)})
            except Exception as e:   # a model that raised did not judge this picture
                errors[check] = f"{type(e).__name__}: {str(e)[:120]}"
                del found[check]
    return {"faces": merge(found["faces"]) if "faces" in found else None,
            "hands": merge(found["hands"]) if "hands" in found else None, "errors": errors}


def subject_of(stem: str):
    """"anchor" or "plate" for a reference candidate's file stem (checkline.SHEET), else None."""
    m = checkline.SHEET.fullmatch(checkline.still_key(stem))
    return m["kind"] if m else None


# ------------------------------------------------------------------------------------------------ the verdict
def decide(subject: str, faces, hands, errors=None) -> dict:
    """The verdict of one reference candidate. `subject`: "anchor" or "plate"; faces: [{"eyes", "frontal", "box"}] or
    None (the check did not run); hands: [{"wrist", "box"}] or None; errors: {check: why it did not run}.
    fail = a certain defect (needs_review is then false); needs_review = it could not be judged; pass only if
    neither. See the module doc for what each subject is expected to show."""
    errors = errors or {}
    fail, review, notes, eyes = False, False, [], 0
    if faces is None:
        review = True
        notes.append(CHECK_NOTE["faces"] + errors.get("faces", "no reason recorded"))
    else:
        for f in faces:
            eyes += f["eyes"]
            if f["eyes"] != 2 and subject == "anchor":   # on a plate every face is the fail below
                if f["frontal"]:
                    fail = True
                    notes.append("frontal face with %d visible eye(s)" % f["eyes"])
                else:
                    review = True
                    notes.append("profile face with %d visible eye(s)" % f["eyes"])
        if subject == "anchor" and not faces:
            review = True
            notes.append(NO_FACE + ": the sheet's faces could not be judged")
    if hands is None:
        review = True
        notes.append(CHECK_NOTE["hands"] + errors.get("hands", "no reason recorded"))
    elif subject == "anchor":
        figures = [figure(f["box"]) for f in faces or []]
        loose = [h for h in hands if not any(x0 <= h["wrist"][0] <= x1 and y0 <= h["wrist"][1] <= y1
                                             for x0, y0, x1, y1 in figures)]
        if not hands:
            review = True
            notes.append(HAND_UNJUDGED + ": no hand was found on the character sheet")
        elif loose:
            review = True
            notes.append(HAND_UNJUDGED + ": %d of %d hand(s) lie outside the figure of every face found (there is "
                         "no person box on the CPU)" % (len(loose), len(hands)))
    if subject == "plate" and (faces or hands):
        fail = True
        notes.append(PLATE_FAIL + ": %d face(s) and %d hand(s) found" % (len(faces or []), len(hands or [])))
    return {"eyes": eyes, "faces": None if faces is None else len(faces), "hands": None if hands is None else len(hands),
            "hands_detached": False, "anachronisms": [], "anchor_similarity": None,
            "pass": not fail and not review, "needs_review": review and not fail, "notes": notes}


def judge(image, backend):
    """The whole verdict document of one candidate file, or None when nothing can be said: the file is not a reference
    candidate, it cannot be read, or neither check can run."""
    image = Path(image)
    subject = subject_of(image.stem)
    if subject is None:
        return None
    try:
        from PIL import Image
        with Image.open(image) as im:
            rgb = np.asarray(im.convert("RGB"), np.uint8)
    except Exception:
        return None
    found = detect(backend, rgb)
    if found["faces"] is None and found["hands"] is None:
        return None
    verdict = decide(subject, found["faces"], found["hands"], found["errors"])
    return {"schema": SCHEMA, "subject": subject, "image_sha256": _sha(image), **verdict,
            "checks": {c: found["errors"].get(c, "ran") for c in CHECK_MODEL},
            "models": dict(sorted((getattr(backend, "models", None) or {}).items())),
            "detection": {"tile_grids": list(TILE_GRIDS), "tile_overlap": TILE_OVERLAP, "tile_upscale": TILE_UPSCALE,
                          "merge_iou": MERGE_IOU, "max_found": MAX_FOUND, "eye_open_ear": EYE_OPEN_EAR,
                          "frontal": list(FRONTAL), "figure": dict(FIGURE)}}


def gate_path(image) -> Path:
    image = Path(image)
    return image.with_name(image.stem + ".gate.json")


def _mine(path: Path):
    """True when the gate file is this gate's (or unreadable, so nobody's verdict), False for another gate's."""
    try:
        doc = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return True
    return isinstance(doc, dict) and doc.get("schema") == SCHEMA


def write_verdict(image, verdict: dict) -> Path:
    """`<stem>.gate.json` beside the image, written whole or not at all (the notebook's layout: indent 1, sorted)."""
    p = gate_path(image)
    fd, tmp = tempfile.mkstemp(dir=p.parent, prefix=".gate-", suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(json.dumps(verdict, indent=1, sort_keys=True) + "\n")
        os.replace(tmp, p)
    except BaseException:
        Path(tmp).unlink(missing_ok=True)
        raise
    return p


def word(verdict) -> str:
    if verdict is None:
        return "NOT RUN"
    return "pass" if verdict["pass"] else ("REVIEW" if verdict["needs_review"] else "FAIL")


def gate_files(files: dict, backend, dry_run=False) -> list:
    """Every candidate ({stem: path}) through `judge`; each verdict is written beside its picture unless dry_run.
    Returns one row per file: {file, subject, verdict (the document or None), state, wrote, why}. state is "pass",
    "REVIEW", "FAIL", "NOT RUN" (nothing written) or "kept" (another gate's verdict is beside the picture: it is
    left as it is)."""
    rows = []
    for stem, path in sorted(files.items()):
        path = Path(path)
        row = {"file": path.name, "subject": subject_of(stem), "verdict": None, "state": "NOT RUN", "wrote": None,
               "why": ""}
        rows.append(row)
        if row["subject"] is None:
            row["why"] = "not a reference sheet or plate (anchor-<who>-<state>, plate-<location>-<tod>)"
            continue
        if gate_path(path).is_file() and not _mine(gate_path(path)):
            row.update(state="kept", why=f"{gate_path(path).name} is another gate's verdict: left as it is")
            continue
        verdict = judge(path, backend)
        if verdict is None:
            why = getattr(backend, "unavailable", None) or {}
            row["why"] = "; ".join(f"{CHECK_NOTE[c]}{why[c]}" for c in CHECK_MODEL if c in why) \
                or "the picture cannot be read"
            continue
        row.update(verdict=verdict, state=word(verdict), why="; ".join(verdict["notes"]))
        if not dry_run:
            row["wrote"] = write_verdict(path, verdict)
    return rows


def gate_job(root, job_id: str, models=None, dry_run=False) -> list:
    """`gate_files` over the candidates of an imported reference job of the title: a sheets job, or an edit or
    touch-up job whose target is the title's references (the jobs `refpipe-freeze` freezes from). A film's stills are
    judged by the stills notebook's gate, not here."""
    from . import cli, colab_jobs, refsheets
    rec = cli._record(root)
    job = next((j for j in cli._jobs(rec) if j["job_id"] == job_id), None)
    if job is None:
        raise cli.Stop(f"{job_id} is not a job of this title", f"{cli.PROG} status --root {root}")
    if not job.get("imported"):
        raise cli.Stop(f"{job_id} is not imported: nothing to gate", f"{cli.PROG} status --root {root}")
    reference = job["kind"] == "sheets" or (job["kind"] in refsheets.FIX_KINDS
                                            and job.get("target") == colab_jobs.SHEETS_TARGET)
    if not reference:
        raise cli.Stop(f"{job_id} is a {job['kind']} job of {job.get('target')}: this gate judges reference candidates "
                       f"only (a sheets job, or an edit or touch-up of {colab_jobs.SHEETS_TARGET}); a film's stills "
                       "are judged by the stills job's own gate",
                       f"{cli.PROG} check-candidates --root {root} --job {job_id}")
    kind = job["kind"] if (rec.root / job["kind"] / job_id).is_dir() else "stills"
    files = cli._stills_files(rec, job_id, kind)
    backend = BACKEND_FACTORY(models_dir(models))
    try:
        return gate_files(files, backend, dry_run=dry_run)
    finally:
        getattr(backend, "close", lambda: None)()
