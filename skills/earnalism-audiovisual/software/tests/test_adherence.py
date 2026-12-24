"""Episodic films plan Task 5: the adherence review hand-off (design 7.2.4).

orchestrate writes contact sheets and a review request, then WAITS on root; root writes the review record (the only
writer of review files); eav only reads it. No test here spends anything or needs a network."""
import json
from pathlib import Path

import pytest
from PIL import Image

from eav import adherence

JOB = "the-garden-stills-f01"


def _png(path, size=(400, 225), colour=(120, 80, 40)):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Image.new("RGB", size, colour).save(path)
    return Path(path)


def _shot(root, n, sid="f01s001", kind="still", media=None, sha=None, **plan):
    key = f"{sid}-{n}"
    path = media or _png(Path(root) / "stills" / JOB / f"{key}--c1.png", colour=(n * 5 % 255, 90, 40))
    line = {"subject": f"a room {n}", "framing": "wide", "layer": "present", "motion": "static",
            "bible_refs": [], "fidelity": "no frame contradicts the text", **plan}
    return {"key": key, "take": None, "kind": kind, "media": [path], "media_sha256": sha or f"{n:064x}",
            "plan_line": line}


def test_batches_of_36_and_sheets_of_6(tmp_path):
    """37 shots make two batches (36 + 1); the first holds 6 sheets of 6 tiles. Fails if the batch or sheet size is
    wrong (design 7.2.4: a batch is 6 sheets, at most 36 shots)."""
    assert (adherence.SHOTS_PER_SHEET, adherence.SHEETS_PER_BATCH, adherence.TILE_MIN_W) == (6, 6, 640)
    shots = [_shot(tmp_path, n) for n in range(1, 38)]
    files = adherence.write_requests(tmp_path, JOB, shots)
    assert [p.name for p in files] == [f"review-request-{JOB}-1.json", f"review-request-{JOB}-2.json"]
    one, two = (json.loads(p.read_text()) for p in files)
    assert one["schema"] == adherence.REQUEST_SCHEMA == "earnalism.audiovisual-review-request.v1"
    assert (len(one["shots"]), len(two["shots"])) == (36, 1)
    assert len(one["sheets"]) == 6 and len(two["sheets"]) == 1
    per_sheet = {}
    for e in one["shots"]:
        per_sheet.setdefault(e["sheet"], []).append(e["tile"]["index"])
    assert all(v == list(range(6)) for v in per_sheet.values()) and len(per_sheet) == 6
    assert adherence.pending(tmp_path, JOB) == [1, 2]


def test_request_entry_carries_the_plan_line_and_both_hashes(tmp_path):
    """Each entry holds {key, media_sha256, plan_line_sha256, plan_line, sheet, tile}; the plan line has exactly the six
    fields root reviews against. Fails if a field is dropped or the plan hash does not follow the line."""
    [path] = adherence.write_requests(tmp_path, JOB, [_shot(tmp_path, 1, bible_refs=["amma"])])
    [e] = json.loads(path.read_text())["shots"]
    assert set(e) >= {"key", "take", "media_sha256", "plan_line_sha256", "plan_line", "sheet", "tile"}
    assert set(e["plan_line"]) == {"subject", "framing", "layer", "motion", "bible_refs", "fidelity"}
    assert e["plan_line"]["bible_refs"] == ["amma"]
    assert e["plan_line_sha256"] == adherence.plan_line_sha256(e["plan_line"])
    assert adherence.plan_line_sha256({**e["plan_line"], "subject": "other"}) != e["plan_line_sha256"]
    assert (tmp_path / e["sheet"]).is_file()


def test_tile_at_least_640_wide(tmp_path):
    """A 400 px still is shown at least 640 px wide, and the plan line is printed beside it (the sheet is wider than
    the tile). Fails if the tile is the source size."""
    [path] = adherence.write_requests(tmp_path, JOB, [_shot(tmp_path, 1)])
    [e] = json.loads(path.read_text())["shots"]
    t = e["tile"]
    assert t["w"] >= adherence.TILE_MIN_W
    with Image.open(tmp_path / e["sheet"]) as im:
        assert im.width >= t["x"] + t["w"] + 200      # the plan line's column is beside the picture
        assert im.height >= t["y"] + t["h"]


def test_a_take_shows_three_frames_and_lists_its_motion_sheet(tmp_path):
    """A Wan take's tile has frames at 10, 50 and 90 % (three tiles of >= 640 px side by side) and the entry lists the
    motion contact sheet. Fails if only one frame is shown or the motion sheet is not listed."""
    frames = [_png(tmp_path / "f" / f"{i}.png", colour=(i * 80, 40, 40)) for i in range(3)]
    sheet = _png(tmp_path / "film_clips" / "j" / "clips" / "k.contact.png", size=(900, 300))
    shot = {**_shot(tmp_path, 2, kind="clip"), "take": "f01s001-2b", "media": frames, "motion_sheet": sheet,
            "frames_at": [0.1, 0.5, 0.9]}
    [path] = adherence.write_requests(tmp_path, JOB, [shot])
    [e] = json.loads(path.read_text())["shots"]
    assert e["take"] == "f01s001-2b" and e["frames_at"] == [0.1, 0.5, 0.9]
    assert e["motion_sheet"] == "film_clips/j/clips/k.contact.png"
    assert len(e["tile"]["frames"]) == 3 and all(f["w"] >= 640 for f in e["tile"]["frames"])
    with Image.open(tmp_path / e["sheet"]) as im:
        assert im.width >= 3 * 640


def _review(root, k, request, **over):
    """What root writes: one entry per request entry, copying its hashes."""
    entries = [{"key": e["key"], "take": e.get("take"), "media_sha256": e["media_sha256"],
                "plan_line_sha256": e["plan_line_sha256"], "adherence": "match", "notes": "ok", "period": "clean",
                "hands": None, "hook": False, **over.get(e["key"], {})} for e in request["shots"]]
    doc = {"schema": adherence.REVIEW_SCHEMA, "job_id": JOB, "batch": k, "shots": entries,
           "reviewer": "claude-root-session", "model": "claude-test", "at": "2026-12-01T10:00:00Z"}
    path = Path(root) / "quality" / "shots" / f"review-{JOB}-{k}.json"
    path.write_text(json.dumps(doc), encoding="utf-8")
    return path


def test_stale_review_ignored(tmp_path):
    """A review entry whose media or plan-line hash differs from the request is ignored, and its batch stays pending
    (the shot is asked for again). Fails if a hash mismatch counts as a review."""
    [path] = adherence.write_requests(tmp_path, JOB, [_shot(tmp_path, 1), _shot(tmp_path, 2)])
    req = json.loads(path.read_text())
    _review(tmp_path, 1, req, **{"f01s001-2": {"media_sha256": "0" * 64}})
    got = adherence.read_review(tmp_path, JOB, 1)
    assert [e["key"] for e in got["shots"]] == ["f01s001-1"]
    assert got["reviewer"] == "claude-root-session"
    assert adherence.pending(tmp_path, JOB) == [1]
    _review(tmp_path, 1, req, **{"f01s001-2": {"plan_line_sha256": "f" * 64}})
    assert adherence.pending(tmp_path, JOB) == [1]
    _review(tmp_path, 1, req)
    assert adherence.pending(tmp_path, JOB) == []


def test_review_needs_root_as_reviewer_and_known_words(tmp_path):
    """A record not written as root's session, or with a verdict outside the schema's words, is not a review. Fails if
    any file named review-*.json counts."""
    [path] = adherence.write_requests(tmp_path, JOB, [_shot(tmp_path, 1)])
    req = json.loads(path.read_text())
    rp = _review(tmp_path, 1, req)
    doc = json.loads(rp.read_text())
    rp.write_text(json.dumps({**doc, "reviewer": "someone else"}))
    assert adherence.read_review(tmp_path, JOB, 1) is None and adherence.pending(tmp_path, JOB) == [1]
    rp.write_text(json.dumps({**doc, "shots": [{**doc["shots"][0], "adherence": "great"}]}))
    assert adherence.read_review(tmp_path, JOB, 1)["shots"] == [] and adherence.pending(tmp_path, JOB) == [1]
    rp.write_text("{not json")
    assert adherence.read_review(tmp_path, JOB, 1) is None


def test_review_is_reused_for_unchanged_media_in_a_later_job(tmp_path):
    """The same key with the same media and plan-line hashes finds the earlier record (a later job, the cut); a changed
    hash does not. Fails if reuse is by key alone."""
    shot = _shot(tmp_path, 1)
    [path] = adherence.write_requests(tmp_path, JOB, [shot])
    _review(tmp_path, 1, json.loads(path.read_text()), **{"f01s001-1": {"notes": "kept"}})
    plan = adherence.plan_line_sha256(shot["plan_line"])
    hit = adherence.find_review(tmp_path, "f01s001-1", None, shot["media_sha256"], plan)
    assert hit and hit["notes"] == "kept"
    assert adherence.find_review(tmp_path, "f01s001-1", None, "9" * 64, plan) is None
    assert adherence.find_review(tmp_path, "f01s001-1", None, shot["media_sha256"], "9" * 64) is None
    # a later job asks for nothing it already has
    assert adherence.write_requests(tmp_path, "other-job", [shot]) == []
    assert adherence.pending(tmp_path, "other-job") == [] and adherence.requested(tmp_path, "other-job")


def test_no_request_before_it_is_written(tmp_path):
    assert adherence.requested(tmp_path, JOB) is False
    assert adherence.pending(tmp_path, JOB) == []
    assert adherence.read_review(tmp_path, JOB, 1) is None


# ------------------------------------------------------------------------------------------------ orchestrate
from unittest import mock  # noqa: E402

from eav import cli, orchestrate, shotscore  # noqa: E402
from tests import _shotflow as flow  # noqa: E402
from tests.test_cli import run  # noqa: E402
from tests.test_orchestrate import NOW  # noqa: E402


def _scan(t):
    return orchestrate.scan(t.root, t.config(), now=NOW)


def test_orchestrate_waits_on_root_until_review(tmp_path):
    """After the film's stills job is imported: a free `shot-score --request` step, then the `adherence_review` wait on
    root with the request files named, no scene is scored or fixed and the owner's pick does not open, until root's record
    matches the request; then one shot-score step per scene; then the pick is the owner's, with scores beside it. Fails if
    scoring runs before the review, the wait is on the owner, or the pick opens early."""
    t = flow.new_title(tmp_path)
    flow.build_stills(t)
    steps = _scan(t)
    [req] = [s for s in steps if s.state == "adherence_request"]
    assert req.argv[:1] == ["shot-score"] and "--request" in req.argv and req.waiting_on == ""
    assert not [s for s in steps if s.state == "shot_score"]
    assert not [s for s in steps if s.state == "stills_pick" and s.waiting_on == "reviewer"]     # the pick waits for the score
    assert orchestrate.ROOT == "root" and orchestrate.WAITS["adherence_review"] == "root"
    orchestrate.check_argv(req.argv)
    with pytest.raises(ValueError):
        orchestrate.check_argv([*req.argv, "--by", "root"])
    assert run(*req.argv)[0] == 0
    steps = _scan(t)
    [wait] = [s for s in steps if s.state == "adherence_review"]
    assert wait.waiting_on == "root" and wait.argv is None and wait.job_id == flow.STILLS
    assert [Path(p).name for p in wait.paths] == [f"review-request-{flow.STILLS}-1.json"]
    assert not [s for s in steps if s.state in ("shot_score", "adherence_request")]
    assert not [s for s in steps if s.state == "stills_pick" and s.waiting_on == "reviewer"]
    # the summary lists the request files for root
    res = orchestrate.run(t.root, t.config(), 1, runner=flow.real_runner, now=lambda: NOW)
    text = Path(res["summary"]).read_text()
    assert "Waiting on root" in text and f"review-request-{flow.STILLS}-1.json" in text
    # a stale record (another media hash) does not clear the wait
    path = flow.write_review(t.root, flow.STILLS)
    doc = json.loads(path.read_text())
    doc["shots"][0]["media_sha256"] = "0" * 64
    path.write_text(json.dumps(doc))
    assert [s.state for s in _scan(t) if s.state == "adherence_review"] == ["adherence_review"]
    flow.write_review(t.root, flow.STILLS)
    steps = _scan(t)
    scoring = [s for s in steps if s.state == "shot_score"]
    assert [s.argv[-1] for s in scoring] == t.sids and all(s.waiting_on == "" for s in scoring)
    assert not [s for s in steps if s.state == "adherence_review"]
    for s in scoring:
        assert run(*s.argv)[0] == 0
    steps = _scan(t)
    assert not [s for s in steps if s.state in ("shot_score", "adherence_request", "adherence_review")]
    assert [s.waiting_on for s in steps if s.state == "stills_pick"] == ["reviewer"] * 2      # the reviewer's pick, once scored
    assert shotscore.read_scores(t.root, 1)[f"{t.sids[0]}-1"]["status"] == "pass"
