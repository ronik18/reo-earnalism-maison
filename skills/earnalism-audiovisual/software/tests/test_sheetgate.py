"""sheetgate: the local hands and faces gate of reference candidates (anchor sheets, location plates and their fixes).

No MediaPipe here: a fake detector backend is injected through sheetgate.BACKEND_FACTORY, the way the check-line tests
inject identitygate.BACKEND_FACTORY. The fake answers on the whole frame only (never on a tile), from what the test
planted for the picture."""
import contextlib
import hashlib
import io
import json
from pathlib import Path

import numpy as np
import pytest
from PIL import Image

from eav import checkline, cli, identitygate, refpolicy, refsheets, sheetgate, stillreview
from eav.record import Record

JOB = "sheets-fixture-1"
ANCHOR, PLATE = "anchor-keeper-day--c1.png", "plate-yard-day--c1.png"
SIZE = (480, 640)   # width, height
BY, QUOTE = "owner", "I pick the first keeper sheet and the first yard plate."
TEMPLATE = Path(sheetgate.__file__).resolve().parent / "templates" / "stills_cell.py.txt"


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def png(colour, size=SIZE) -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", size, colour).save(buf, format="PNG")
    return buf.getvalue()


def face_at(x, y, w=60.0, open_eyes=2, yaw=0.5):
    """478 landmarks of one face whose landmark box starts at (x, y) and is about w wide (the notebook's test face)."""
    s = w / 200.0
    return [((px - 100.0) * s + x, (py - 92.0) * s + y) for px, py in sheetgate.synthetic_face(open_eyes, yaw)]


def hand_at(x, y):
    """21 landmarks of a hand whose wrist is at (x, y)."""
    return [(x, y)] + [(x + 3.0 * k, y - 4.0 * k) for k in range(1, 21)]


class Fake:
    """A detector backend: {(R, G, B) of the picture's first pixel: (faces, hands)}; whole frames only."""

    def __init__(self, seen=None, unavailable=None, boom=()):
        self.seen, self.unavailable, self.boom = seen or {}, dict(unavailable or {}), set(boom)
        self.models = {n: sheetgate.MODELS[n]["sha256"] for n in sheetgate.MODELS
                       if all(sheetgate.CHECK_MODEL[c] != n for c in self.unavailable)}
        self.calls = 0

    def _of(self, rgb, which):
        self.calls += 1
        if which in self.boom:
            raise RuntimeError("the model crashed")
        if (rgb.shape[1], rgb.shape[0]) != SIZE:
            return []
        return list(self.seen.get(tuple(int(v) for v in rgb[0, 0]), ([], []))[0 if which == "faces" else 1])

    def faces(self, rgb):
        return self._of(rgb, "faces")

    def hands(self, rgb):
        return self._of(rgb, "hands")


KEEPER, YARD = (200, 180, 150), (90, 120, 90)
# one face near the top of the keeper sheet and two hands at hip height beside the body; nothing on the yard plate
CLEAN = {KEEPER: ([face_at(210, 80)], [hand_at(190, 330), hand_at(300, 330)]), YARD: ([], [])}


def write(tmp_path, name, colour):
    p = tmp_path / name
    p.write_bytes(png(colour))
    return p


def judged(tmp_path, name, colour, seen, **kw):
    return sheetgate.judge(write(tmp_path, name, colour), Fake(seen, **kw))


# ------------------------------------------------------------------------------------------------ helpers
def test_helpers_agree_with_the_stills_notebook():
    src = TEMPLATE.read_text(encoding="utf-8")
    ns = {"GATE_EYE_OPEN_EAR": 0.15, "GATE_FRONTAL": (0.38, 0.62), "GATE_ANCHOR_PASS": 0.5}
    exec(src[src.index("# --- gate helper begin"):src.index("# --- gate helper end")], ns)
    assert (sheetgate.EYE_OPEN_EAR, sheetgate.FRONTAL) == (0.15, (0.38, 0.62))
    assert f"GATE_EYE_OPEN_EAR = {sheetgate.EYE_OPEN_EAR}" in src and "GATE_FRONTAL = (0.38, 0.62)" in src
    for eyes, yaw in ((2, 0.5), (1, 0.5), (0, 0.5), (2, 0.9), (1, 0.1), (2, 0.38), (2, 0.63)):
        lm = ns["synthetic_face"](eyes, yaw)
        assert sheetgate.synthetic_face(eyes, yaw) == lm
        assert sheetgate.face_report(lm) == ns["face_report"](lm)


def test_models_are_pinned_with_their_sources():
    assert set(sheetgate.MODELS) == {"face_landmarker", "hand_landmarker"}
    src = TEMPLATE.read_text(encoding="utf-8")
    for name, m in sheetgate.MODELS.items():
        assert len(m["sha256"]) == 64 and m["file"] == name + ".task"
        assert m["url"] in src   # the very files the stills notebook loads
    assert set(sheetgate.CHECK_MODEL.values()) == set(sheetgate.MODELS)


def test_subject_is_read_from_the_candidate_name():
    assert sheetgate.subject_of("anchor-keeper-day--c2") == "anchor"
    assert sheetgate.subject_of("plate-yard-day--c1") == "plate"
    assert sheetgate.subject_of("f01s003-4--c1") is None and sheetgate.subject_of("anchor-keeper") is None


# ------------------------------------------------------------------------------------------------ the verdict
def test_a_plate_with_nothing_found_passes_and_an_anchor_with_its_figure_passes(tmp_path):
    plate = judged(tmp_path, PLATE, YARD, CLEAN)
    assert plate["pass"] is True and plate["needs_review"] is False and plate["notes"] == []
    assert (plate["faces"], plate["hands"], plate["eyes"], plate["hands_detached"]) == (0, 0, 0, False)
    assert plate["subject"] == "plate" and plate["schema"] == sheetgate.SCHEMA
    assert plate["image_sha256"] == sha(png(YARD)) and plate["checks"] == {"faces": "ran", "hands": "ran"}
    assert plate["models"] == {n: m["sha256"] for n, m in sheetgate.MODELS.items()}
    anchor = judged(tmp_path, ANCHOR, KEEPER, CLEAN)
    assert anchor["pass"] is True and (anchor["faces"], anchor["hands"], anchor["eyes"]) == (1, 2, 2)
    # the fields the notebook's verdict has, so every reader of a gate.json reads this one
    assert {"eyes", "hands_detached", "anachronisms", "anchor_similarity", "pass", "needs_review", "notes"} <= set(anchor)


def test_a_person_on_a_plate_is_a_certain_fail(tmp_path):
    for seen in (([face_at(100, 100)], []), ([], [hand_at(200, 300)]), ([face_at(100, 100, open_eyes=0)], [])):
        v = judged(tmp_path, PLATE, YARD, {YARD: seen})
        assert v["pass"] is False and v["needs_review"] is False
        assert any(n.startswith(sheetgate.PLATE_FAIL) for n in v["notes"])
        assert (v["faces"], v["hands"]) == (len(seen[0]), len(seen[1]))


def test_an_anchor_is_never_passed_blind(tmp_path):
    # no face found where a character sheet is expected to show one: could not judge, never a pass
    v = judged(tmp_path, ANCHOR, KEEPER, {KEEPER: ([], [])})
    assert v["pass"] is False and v["needs_review"] is True
    assert any(n.startswith("a character is expected but no face was detected") for n in v["notes"])
    assert any(n.startswith("a hand could not be judged") for n in v["notes"])
    # a face, but no hand found: the hands could not be judged
    v = judged(tmp_path, ANCHOR, KEEPER, {KEEPER: ([face_at(210, 80)], [])})
    assert v["pass"] is False and v["needs_review"] is True
    assert [n for n in v["notes"] if n.startswith("a hand could not be judged")]
    assert not [n for n in v["notes"] if n.startswith("a character is expected")]
    # a hand far from the figure of every face found: not called attached, not called detached
    v = judged(tmp_path, ANCHOR, KEEPER, {KEEPER: ([face_at(40, 40, w=20)], [hand_at(430, 600)])})
    assert v["pass"] is False and v["needs_review"] is True and v["hands_detached"] is False
    assert [n for n in v["notes"] if n.startswith("a hand could not be judged")]


def test_a_frontal_face_without_two_eyes_fails_and_a_profile_is_a_flag(tmp_path):
    hands = [hand_at(190, 330)]
    v = judged(tmp_path, ANCHOR, KEEPER, {KEEPER: ([face_at(210, 80, open_eyes=1)], hands)})
    assert v["pass"] is False and v["needs_review"] is False and "frontal face with 1 visible eye(s)" in v["notes"]
    v = judged(tmp_path, ANCHOR, KEEPER, {KEEPER: ([face_at(210, 80, open_eyes=1, yaw=0.9)], hands)})
    assert v["pass"] is False and v["needs_review"] is True and "profile face with 1 visible eye(s)" in v["notes"]


def test_a_check_that_did_not_run_is_said_and_never_passes(tmp_path):
    why = "hand_landmarker.task is missing"
    v = judged(tmp_path, PLATE, YARD, CLEAN, unavailable={"hands": why})
    assert v["pass"] is False and v["needs_review"] is True and v["hands"] is None
    assert v["notes"] == ["hand check did not run: " + why] and v["checks"]["hands"] == why
    assert "hand_landmarker" not in v["models"]
    v = judged(tmp_path, ANCHOR, KEEPER, CLEAN, boom=("faces",))   # the model raised on this picture
    assert v["pass"] is False and v["faces"] is None
    assert [n for n in v["notes"] if n.startswith("face check did not run: RuntimeError")]
    # neither check can run: no verdict at all (nothing is written for it)
    assert judged(tmp_path, PLATE, YARD, CLEAN, unavailable={"hands": why, "faces": "no MediaPipe"}) is None


def test_an_unreadable_picture_gets_no_verdict(tmp_path):
    p = tmp_path / PLATE
    p.write_bytes(b"not a picture")
    assert sheetgate.judge(p, Fake(CLEAN)) is None


def test_tiles_cover_the_frame_and_detections_are_merged_once():
    rgb = np.zeros((300, 400, 3), np.uint8)
    views = list(sheetgate.views(rgb))
    assert len(views) == sum(g * g for g in sheetgate.TILE_GRIDS)
    assert views[0][1:] == (0, 0, 1.0) and views[0][0].shape == rgb.shape
    covered = np.zeros((300, 400), bool)
    for tile, x0, y0, scale in views[1:]:
        h, w = int(round(tile.shape[0] / scale)), int(round(tile.shape[1] / scale))
        covered[y0:y0 + h, x0:x0 + w] = True
    assert covered.all()

    class Twice:   # the same face answered on every view, in that view's own coordinates
        unavailable, models = {}, {}

        def __init__(self):
            self.n = 0

        def faces(self, tile):
            self.n += 1
            return [face_at(10, 10, w=30)] if self.n == 1 else []

        def hands(self, tile):
            return []
    found = sheetgate.detect(Twice(), rgb)
    assert len(found["faces"]) == 1 and found["hands"] == [] and found["errors"] == {}
    a = {"box": (10.0, 10.0, 50.0, 50.0)}
    assert sheetgate.merge([a, {"box": (12.0, 11.0, 52.0, 49.0)}, {"box": (200.0, 10.0, 240.0, 50.0)}]) == \
        [a, {"box": (200.0, 10.0, 240.0, 50.0)}]


# ------------------------------------------------------------------------------------------------ the weights
def test_models_are_located_and_verified_by_sha256(tmp_path, monkeypatch):
    monkeypatch.delenv(sheetgate.MODELS_ENV, raising=False)
    assert sheetgate.models_dir(None) is None
    monkeypatch.setenv(sheetgate.MODELS_ENV, str(tmp_path / "env"))
    assert sheetgate.models_dir(None) == tmp_path / "env" and sheetgate.models_dir(tmp_path / "x") == tmp_path / "x"
    path, why = sheetgate.locate("face_landmarker", None)
    assert path is None and sheetgate.MODELS_ENV in why and "--models" in why
    path, why = sheetgate.locate("face_landmarker", tmp_path)
    assert path is None and "face_landmarker.task is missing" in why and sheetgate.MODELS["face_landmarker"]["url"] in why
    (tmp_path / "face_landmarker.task").write_bytes(b"another file")
    path, why = sheetgate.locate("face_landmarker", tmp_path)
    assert path is None and "sha256" in why and "pinned" in why
    monkeypatch.setitem(sheetgate.MODELS["face_landmarker"], "sha256", sha(b"another file"))
    assert sheetgate.locate("face_landmarker", tmp_path) == (tmp_path / "face_landmarker.task", "")


def test_the_real_backend_says_why_it_cannot_run_and_loads_nothing(tmp_path):
    b = sheetgate.MediaPipeBackend(tmp_path)          # an empty directory: no model file at all
    assert set(b.unavailable) == {"faces", "hands"} and b.models == {}
    assert all("missing" in why for why in b.unavailable.values())
    b = sheetgate.MediaPipeBackend(None)
    assert set(b.unavailable) == {"faces", "hands"}


def test_the_real_models_judge_a_blank_plate_when_they_are_here(tmp_path):
    # runs only where MediaPipe and the two pinned files are present (EAV_SHEETGATE_MODELS); skipped elsewhere
    import os
    if not os.environ.get(sheetgate.MODELS_ENV):
        pytest.skip(f"{sheetgate.MODELS_ENV} is not set")
    b = sheetgate.MediaPipeBackend(sheetgate.models_dir(None))
    if b.unavailable:
        pytest.skip("; ".join(b.unavailable.values()))
    try:
        v = sheetgate.judge(write(tmp_path, PLATE, YARD), b)
        assert v["pass"] is True and (v["faces"], v["hands"]) == (0, 0) and v["checks"] == {"faces": "ran", "hands": "ran"}
        assert v["models"] == {n: m["sha256"] for n, m in sheetgate.MODELS.items()}
        v = sheetgate.judge(write(tmp_path, ANCHOR, KEEPER), b)     # a blank anchor sheet: seen, and not passed
        assert v["pass"] is False and v["needs_review"] is True
    finally:
        b.close()


def test_the_module_never_downloads():
    import ast
    tree = ast.parse(Path(sheetgate.__file__).read_text(encoding="utf-8"))
    names = {a.name.split(".")[0] for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names} \
        | {(n.module or "").split(".")[0] for n in ast.walk(tree) if isinstance(n, ast.ImportFrom) and n.level == 0}
    assert not names & {"urllib", "requests", "http", "socket", "subprocess", "ftplib", "httpx", "huggingface_hub"}


# ------------------------------------------------------------------------------------------------ the check line reads it
def gate_file(p, notebook=False, **kw):
    """A gate verdict beside the picture: the sheet gate's own (its schema and this file's sha256), or with `notebook`
    the Colab notebook's, which carries neither and is the gate of a film still only."""
    doc = {"eyes": 0, "hands_detached": False, "anachronisms": [], "anchor_similarity": None, "pass": True,
           "needs_review": False, "notes": [],
           **({} if notebook else {"schema": sheetgate.SCHEMA, "image_sha256": sha(p.read_bytes())}), **kw}
    p.with_name(p.stem + ".gate.json").write_text(json.dumps({k: v for k, v in doc.items() if v is not ...}),
                                                  encoding="utf-8")


ANCHOR_SHOT = {"sheet": "anchor", "key": "anchor-keeper-day", "subject": "reference anchor", "bible_refs": ["keeper"]}
PLATE_SHOT = {"sheet": "plate", "key": "plate-yard-day", "subject": "reference plate", "bible_refs": []}


def test_an_anchor_sheet_may_show_its_character_more_than_once(tmp_path):
    # a turnaround shows one character three times and a group sheet several people: six eyes are not an extra face
    p = write(tmp_path, ANCHOR, KEEPER)
    gate_file(p, eyes=6, faces=3)
    assert checkline.detect_faces(p, ANCHOR_SHOT)["verdict"] == "pass"
    # a film still keeps the bound: more eyes than its cast can have is an extra face (unchanged)
    still = write(tmp_path, "f01s003-4--c1.png", KEEPER)
    gate_file(still, notebook=True, eyes=6)
    assert checkline.detect_faces(still, {"subject": "x", "bible_refs": ["keeper"]})["verdict"] == "fail"
    gate_file(p, eyes=3, faces=2, notes=["frontal face with 1 visible eye(s)"], **{"pass": False})
    assert checkline.detect_faces(p, ANCHOR_SHOT)["verdict"] == "fail"


def test_a_plate_with_any_face_or_hand_fails_the_faces_row(tmp_path):
    p = write(tmp_path, PLATE, YARD)
    gate_file(p, eyes=0, faces=0, hands=0)
    assert checkline.detect_faces(p, PLATE_SHOT)["verdict"] == "pass"
    for kw in ({"faces": 1, "eyes": 0}, {"hands": 1}, {"eyes": 2}):   # a face with closed eyes is still a face
        gate_file(p, **{"eyes": 0, "faces": 0, "hands": 0, **kw})
        v = checkline.detect_faces(p, PLATE_SHOT)
        assert v["verdict"] == "fail", kw
    assert "plate" in v["detail"]


def test_a_gate_verdict_of_another_picture_is_not_read(tmp_path):
    p = write(tmp_path, PLATE, YARD)
    gate_file(p, faces=0, hands=0, image_sha256=sha(png(YARD)))
    assert checkline.detect_hands(p, PLATE_SHOT)["verdict"] == "pass"
    assert checkline.detect_faces(p, PLATE_SHOT)["verdict"] == "pass"
    p.write_bytes(png((1, 2, 3)))                       # the picture changed after it was gated
    for fn in (checkline.detect_hands, checkline.detect_faces):
        v = fn(p, PLATE_SHOT)
        assert v["verdict"] == "unreviewed" and "another picture" in v["detail"]
    gate_file(p, faces=0, hands=0)                      # gated again: this picture's verdict
    assert checkline.detect_hands(p, PLATE_SHOT)["verdict"] == "pass"


def test_a_sheet_is_read_only_from_the_sheet_gates_own_verdict_of_this_file(tmp_path):
    # final review, 16 Dec 2026: a hand-written {"pass": true}, the notebook's verdict (no schema, no sha256) and a
    # sheet gate verdict that names no picture are no gate of a reference sheet
    p = write(tmp_path, PLATE, YARD)
    for doc in ({"pass": True}, {"pass": True, "schema": sheetgate.SCHEMA},
                {"pass": True, "image_sha256": sha(p.read_bytes())}):
        p.with_name(p.stem + ".gate.json").write_text(json.dumps(doc), encoding="utf-8")
        for fn in (checkline.detect_hands, checkline.detect_faces):
            assert fn(p, PLATE_SHOT)["verdict"] == "unreviewed", doc
    gate_file(p, notebook=True, faces=0, hands=0)
    assert checkline.detect_hands(p, PLATE_SHOT)["verdict"] == "unreviewed"
    still = write(tmp_path, "f01s003-4--c1.png", KEEPER)   # a film still is read from the notebook's verdict, as before
    gate_file(still, notebook=True, eyes=2)
    assert checkline.detect_hands(still, {"subject": "x", "bible_refs": ["keeper"]})["verdict"] == "pass"


def test_a_sheet_the_gate_could_not_judge_is_unreviewed_never_passed(tmp_path):
    # final review, 16 Dec 2026: needs_review read as a pass when its note was not one of the known prefixes
    p = write(tmp_path, ANCHOR, KEEPER)
    rows = lambda: (checkline.detect_hands(p, ANCHOR_SHOT)["verdict"], checkline.detect_faces(p, ANCHOR_SHOT)["verdict"])
    gate_file(p, eyes=1, faces=1, needs_review=True, notes=["profile face with 1 visible eye(s)"], **{"pass": False})
    assert rows() == ("pass", "unreviewed")                 # the note is plainly the face check's
    gate_file(p, eyes=2, faces=1, needs_review=True, notes=[], **{"pass": False})
    assert rows() == ("unreviewed", "unreviewed")           # nothing says which check could not judge
    gate_file(p, eyes=2, faces=1, needs_review=True, notes=["something new the gate may say one day"],
              **{"pass": False})
    assert rows() == ("unreviewed", "unreviewed")
    gate_file(p, eyes=2, faces=1, needs_review=True, notes=["a hand could not be judged attached or detached: x"],
              **{"pass": False})
    assert rows() == ("unreviewed", "pass")
    gate_file(p, eyes=2, faces=1)
    assert rows() == ("pass", "pass")


def test_what_the_gate_writes_is_what_the_check_line_reads(tmp_path):
    def rows(name, colour, seen, shot, **kw):
        p = write(tmp_path, name, colour)
        v = sheetgate.judge(p, Fake(seen, **kw))
        sheetgate.write_verdict(p, v)
        return checkline.detect_hands(p, shot)["verdict"], checkline.detect_faces(p, shot)["verdict"]

    assert rows(PLATE, YARD, CLEAN, PLATE_SHOT) == ("pass", "pass")
    assert rows(ANCHOR, KEEPER, CLEAN, ANCHOR_SHOT) == ("pass", "pass")
    assert rows(PLATE, YARD, {YARD: ([face_at(9, 9)], [])}, PLATE_SHOT) == ("pass", "fail")
    assert rows(PLATE, YARD, {YARD: ([], [hand_at(9, 9)])}, PLATE_SHOT) == ("pass", "fail")
    assert rows(ANCHOR, KEEPER, {KEEPER: ([], [])}, ANCHOR_SHOT) == ("unreviewed", "unreviewed")
    assert rows(ANCHOR, KEEPER, {KEEPER: ([face_at(210, 80)], [])}, ANCHOR_SHOT) == ("unreviewed", "pass")
    assert rows(ANCHOR, KEEPER, {KEEPER: ([face_at(210, 80, open_eyes=0)], [hand_at(190, 330)])}, ANCHOR_SHOT) == \
        ("pass", "fail")
    assert rows(PLATE, YARD, CLEAN, PLATE_SHOT, unavailable={"hands": "no model"}) == ("unreviewed", "pass")
    assert rows(PLATE, YARD, CLEAN, PLATE_SHOT, unavailable={"faces": "no model"}) == ("pass", "unreviewed")


# ------------------------------------------------------------------------------------------------ the command, end to end
def run_cli(*argv):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(buf):
        code = cli.main([str(a) for a in argv])
    return code, buf.getvalue()


def imported_job(rec, job_id, kind, target, files):
    """An imported job as `cli._jobs` and `colab_jobs._imported_images` see one (a colab_job row, target, artifacts)."""
    job_dir = rec.root / "jobs" / job_id
    job_dir.mkdir(parents=True)
    for name in ("inputs.zip", "build-manifest.json", "nb.ipynb"):
        (job_dir / name).write_text("{}")
    rec.add_artifact("colab_job", job_dir / "nb.ipynb", {
        "job_id": job_id, "job_kind": kind, "forecast_units": 0.0, "month": "2026-12",
        "inputs_zip": f"jobs/{job_id}/inputs.zip", "manifest": f"jobs/{job_id}/build-manifest.json"})
    rec.event("cli", "job_target", {"job_id": job_id, "target": target, "kind": kind})
    folder = rec.root / kind / job_id
    folder.mkdir(parents=True)
    for name, data in files.items():
        (folder / name).write_bytes(data)
        rec.add_artifact(kind, folder / name, {"job_id": job_id, "job_kind": kind})
    rec.event("import", "accepted", {"job_id": job_id, "kind": kind})


@pytest.fixture
def title(tmp_path, monkeypatch):
    """A title with one imported sheets job (an anchor sheet and a plate), a world bible that has the character, and
    every other detector of the check line answered by a fake (no weights, no OCR binary, no OpenCV needed)."""
    rec = Record.create(tmp_path / "rec", "fixture", {"x": 1})
    rec.data["pipeline"] = refpolicy.PIPELINE
    rec._save()
    files = {ANCHOR: png(KEEPER), PLATE: png(YARD)}
    imported_job(rec, JOB, "sheets", "refs", files)
    (rec.root / "specs").mkdir(exist_ok=True)
    (rec.root / "specs" / "world-bible.json").write_text(json.dumps(
        {"characters": {"keeper": {"appearance": "a tall keeper in a grey coat"}}}), encoding="utf-8")

    class NoFaces:
        def detect(self, img):
            return []

    class NoLetters:
        @staticmethod
        def image_to_string(img):
            return ""

    monkeypatch.setattr(identitygate, "BACKEND_FACTORY", lambda: NoFaces())
    monkeypatch.setattr(checkline, "_tesseract", lambda: NoLetters)
    monkeypatch.setattr(checkline, "_largest_blob", lambda mask: 0)
    monkeypatch.setattr(cli, "REPO", tmp_path)   # freeze names the frozen anchor in the bible by a repository path
    monkeypatch.delenv(sheetgate.MODELS_ENV, raising=False)
    return rec.root, files


def review_clean(root, files):
    doc = stillreview.load(root)
    for name, data in files.items():
        doc["records"][sha(data)] = {"key": Path(name).stem, "kind": "still", "verdict": "clean", "defects": [],
                                     "reviewer": "an independent reviewer", "at": "2026-12-16T00:00:00Z"}
    stillreview.save(root, doc)


def picks_file(root):
    p = root.parent / "picks.json"
    p.write_text(json.dumps({"anchor-keeper-day": {"job": JOB, "file": ANCHOR},
                             "plate-yard-day": {"job": JOB, "file": PLATE}}), encoding="utf-8")
    return p


def freeze(root):
    return run_cli("refpipe-freeze", "--root", root, "--picks", picks_file(root), "--by", BY, "--quote", QUOTE)


def test_a_sheets_job_goes_from_the_gate_through_the_check_line_to_a_frozen_reference(title, monkeypatch):
    root, files = title
    fake = Fake(CLEAN)
    monkeypatch.setattr(sheetgate, "BACKEND_FACTORY", lambda models: fake)
    folder = root / "sheets" / JOB
    # before the gate: as every title stands today, both rows unreviewed, nothing clean, nothing frozen
    review_clean(root, files)
    code, out = run_cli("check-candidates", "--root", root, "--job", JOB)
    assert code == 5 and "unreviewed:hands" in out and "unreviewed:faces" in out
    code, out = freeze(root)
    assert code == 2 and "not clean" in out and not (root / "refs" / "refs.json").exists()
    # a dry run judges and writes nothing
    code, out = run_cli("gate-candidates", "--root", root, "--job", JOB, "--dry-run")
    assert code == 0 and "would write" in out and not list(folder.glob("*.gate.json"))
    # the gate: no hand-written gate file anywhere
    code, out = run_cli("gate-candidates", "--root", root, "--job", JOB)
    assert code == 0, out
    assert sorted(p.name for p in folder.glob("*.gate.json")) == [Path(n).stem + ".gate.json" for n in sorted(files)]
    for name, data in files.items():
        doc = json.loads((folder / (Path(name).stem + ".gate.json")).read_text(encoding="utf-8"))
        assert doc["pass"] is True and doc["image_sha256"] == sha(data) and doc["schema"] == sheetgate.SCHEMA
    assert sorted(cli._stills_files(Record.load(root), JOB, "sheets")) == sorted(Path(n).stem for n in files)
    code, out = run_cli("check-candidates", "--root", root, "--job", JOB)
    assert code == 0 and "2 of 2 candidate(s) clean" in out, out
    report = json.loads((root / "review" / f"check-{JOB}.json").read_text(encoding="utf-8"))
    for c in report["candidates"]:
        assert c["clean"] is True and c["detections"]["hands"]["verdict"] == "pass"
        assert c["detections"]["faces"]["verdict"] == "pass"
    code, out = freeze(root)
    assert code == 0, out
    refs = refsheets.load(root)
    assert refs["anchors"]["anchor-keeper-day"]["sha256"] == sha(files[ANCHOR])
    assert refs["plates"]["plate-yard-day"]["sha256"] == sha(files[PLATE])
    assert refs["anchors"]["anchor-keeper-day"]["check"] == f"review/check-{JOB}.json"
    bible = json.loads((root / "specs" / "world-bible.json").read_text(encoding="utf-8"))
    assert bible["characters"]["keeper"]["anchor_file"]["sha256"] == sha(files[ANCHOR])


def test_the_gate_does_not_change_what_clean_requires(title, monkeypatch):
    root, files = title
    monkeypatch.setattr(sheetgate, "BACKEND_FACTORY", lambda models: Fake(CLEAN))
    assert run_cli("gate-candidates", "--root", root, "--job", JOB)[0] == 0
    # gated, but no review record: not clean
    code, out = run_cli("check-candidates", "--root", root, "--job", JOB)
    assert code == 5 and "unreviewed:review" in out and "unreviewed:hands" not in out
    assert freeze(root)[0] == 2
    # gated and reviewed, with a recorded defect on the plate: the anchor is clean, the plate is not
    review_clean(root, files)
    doc = stillreview.load(root)
    doc["records"][sha(files[PLATE])].update(verdict="defect", defects=[
        {"severity": "medium", "kind": "object", "detail": "a lamp post at the left edge", "source": "review"}])
    stillreview.save(root, doc)
    code, out = run_cli("check-candidates", "--root", root, "--job", JOB)
    assert code == 0 and "1 of 2 candidate(s) clean" in out and "review:medium:object" in out
    code, out = freeze(root)
    assert code == 2 and "not clean" in out and not (root / "refs" / "refs.json").exists()


def test_a_gate_fail_keeps_the_candidate_from_being_frozen(title, monkeypatch):
    root, files = title
    review_clean(root, files)   # even a reviewer's clean record does not lift a detector fail
    monkeypatch.setattr(sheetgate, "BACKEND_FACTORY", lambda models: Fake({**CLEAN, YARD: ([face_at(60, 60)], [])}))
    code, out = run_cli("gate-candidates", "--root", root, "--job", JOB)
    assert code == 0 and "FAIL" in out
    code, out = run_cli("check-candidates", "--root", root, "--job", JOB)
    assert code == 0 and "1 of 2 candidate(s) clean" in out and "fail:faces" in out
    assert freeze(root)[0] == 2 and not (root / "refs" / "refs.json").exists()


def test_a_missing_model_leaves_the_rows_unreviewed_and_freeze_refused(title, tmp_path):
    root, files = title
    review_clean(root, files)
    empty = tmp_path / "no-models"
    empty.mkdir()
    code, out = run_cli("gate-candidates", "--root", root, "--job", JOB, "--models", empty)   # the real backend
    assert code == 1, out
    assert "face_landmarker.task is missing" in out and "hand_landmarker.task is missing" in out
    assert not list((root / "sheets" / JOB).glob("*.gate.json"))        # nothing written for a check that did not run
    code, out = run_cli("gate-candidates", "--root", root, "--job", JOB)   # no directory named at all
    assert code == 1 and sheetgate.MODELS_ENV in out and not list((root / "sheets" / JOB).glob("*.gate.json"))
    code, out = run_cli("check-candidates", "--root", root, "--job", JOB)
    assert code == 5 and "unreviewed:hands" in out and "unreviewed:faces" in out
    code, out = freeze(root)
    assert code == 2 and "not clean" in out and not (root / "refs" / "refs.json").exists()


def test_one_missing_model_writes_only_the_check_that_ran(title, monkeypatch):
    root, files = title
    review_clean(root, files)
    monkeypatch.setattr(sheetgate, "BACKEND_FACTORY",
                        lambda models: Fake(CLEAN, unavailable={"hands": "hand_landmarker.task is missing"}))
    code, out = run_cli("gate-candidates", "--root", root, "--job", JOB)
    assert code == 1 and "hand check did not run" in out
    code, out = run_cli("check-candidates", "--root", root, "--job", JOB)
    assert code == 5 and "unreviewed:hands" in out and "unreviewed:faces" not in out
    assert freeze(root)[0] == 2


def test_a_rerun_replaces_its_own_verdict_and_keeps_anyone_elses(title, monkeypatch):
    root, files = title
    folder = root / "sheets" / JOB
    other = folder / (Path(PLATE).stem + ".gate.json")
    other.write_text(json.dumps({"pass": True, "needs_review": False, "notes": [], "eyes": 0}), encoding="utf-8")
    monkeypatch.setattr(sheetgate, "BACKEND_FACTORY", lambda models: Fake({**CLEAN, YARD: ([face_at(60, 60)], [])}))
    code, out = run_cli("gate-candidates", "--root", root, "--job", JOB)
    assert code == 1 and "kept" in out
    assert "schema" not in json.loads(other.read_text(encoding="utf-8"))          # not this gate's file: left alone
    mine = folder / (Path(ANCHOR).stem + ".gate.json")
    first = mine.read_text(encoding="utf-8")
    assert json.loads(first)["pass"] is True
    monkeypatch.setattr(sheetgate, "BACKEND_FACTORY", lambda models: Fake({KEEPER: ([], [])}))
    run_cli("gate-candidates", "--root", root, "--job", JOB)
    second = mine.read_text(encoding="utf-8")
    assert second != first and json.loads(second)["pass"] is False                # its own verdict is written again
    # no check can run now: nothing is written, and the verdict of the run that did judge this picture stands
    monkeypatch.setattr(sheetgate, "BACKEND_FACTORY",
                        lambda models: Fake(CLEAN, unavailable={"hands": "gone", "faces": "gone"}))
    code, out = run_cli("gate-candidates", "--root", root, "--job", JOB)
    assert code == 1 and "gone" in out and mine.read_text(encoding="utf-8") == second


def test_only_reference_jobs_are_gated(title, monkeypatch):
    root, files = title
    monkeypatch.setattr(sheetgate, "BACKEND_FACTORY", lambda models: Fake(CLEAN))
    imported_job(Record.load(root), "stills-film-1", "stills", "film-01", {"f01s001-1--c1.png": png(KEEPER)})
    folder = root / "stills" / "stills-film-1"
    code, out = run_cli("gate-candidates", "--root", root, "--job", "stills-film-1")
    assert code == 2 and "reference" in out and not list(folder.glob("*.gate.json"))
    # a reference fix (an edit of a sheet, target refs) is gated like the sheet it fixes
    imported_job(Record.load(root), "edit-fix-1", "edit", "refs", {PLATE: png(YARD)})
    code, out = run_cli("gate-candidates", "--root", root, "--job", "edit-fix-1")
    assert code == 0 and (root / "edit" / "edit-fix-1" / (Path(PLATE).stem + ".gate.json")).is_file(), out
    code, out = run_cli("gate-candidates", "--root", root, "--job", "sheets-nope")
    assert code == 2 and not list((root / "sheets" / JOB).glob("*.gate.json"))


def test_gate_candidates_is_registered_with_the_reference_lane():
    from eav import cli_refpipe
    p = cli._parser()
    args = p.parse_args(["gate-candidates", "--root", "x", "--job", "j", "--models", "m", "--dry-run"])
    assert (args.command, args.job, args.models, args.dry_run) == ("gate-candidates", "j", "m", True)
    assert cli.COMMANDS["gate-candidates"] is cli_refpipe.cmd_gate_candidates and "gate-candidates" in cli_refpipe.NAMES
