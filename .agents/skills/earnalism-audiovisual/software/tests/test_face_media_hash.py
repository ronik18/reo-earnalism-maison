"""The face media a cut records is hashed from the pick file qc re-hashes, not from a trimmed copy the film shows."""
import hashlib
import tempfile
from pathlib import Path
from types import SimpleNamespace

from eav import cli


def test_still_face_media_hashes_the_pick_not_the_trimmed_copy():
    with tempfile.TemporaryDirectory() as d:
        root = Path(d)
        pick = root / "stills" / "job" / "f01s001-2--c1.png"
        shown = root / "film" / "stills-trimmed" / "f01s001-2.png"
        for p, data in ((pick, b"the pick"), (shown, b"the trimmed copy")):
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_bytes(data)
        rec = SimpleNamespace(root=root)
        shot = {"n": 2, "motion": "still"}
        picks = {"f01s001": {"f01s001-2": {"path": pick}}}
        (m,) = cli._shot_face_media(rec, "film-01", "f01s001", shot, {"image": shown}, picks)
        assert m["path"] == "stills/job/f01s001-2--c1.png"
        assert m["sha256"] == hashlib.sha256(b"the pick").hexdigest()   # what qc recomputes from m["path"]


def _rec_with_retouch(root, source_sha, undone=False):
    ret = root / "stills" / "retouch" / "f01s001-2--c1-1.png"
    ret.parent.mkdir(parents=True, exist_ok=True)
    ret.write_bytes(b"retouched")
    art = {"kind": "still_retouch", "path": "stills/retouch/f01s001-2--c1-1.png",
           "sha256": hashlib.sha256(b"retouched").hexdigest(),
           "meta": {"target": "film-01", "key": "f01s001-2--c1", "source_job_id": "stills-aa", "source_sha256": source_sha}}
    events = [{"stage": "retouch", "result": "undone", "detail": {"path": art["path"]}}] if undone else []
    return SimpleNamespace(root=root, data={"artifacts": [art], "events": events})


def test_a_live_retouch_of_exactly_this_pick_replaces_it_for_the_film_and_the_gates():
    with tempfile.TemporaryDirectory() as d:
        root = Path(d)
        sha = hashlib.sha256(b"the pick").hexdigest()
        choice = {"file": "stills/stills-aa/f01s001-2--c1.png", "sha256": sha}
        got = cli._live_pick_retouch(_rec_with_retouch(root, sha), "film-01", "stills-aa", choice)
        assert got == (root / "stills/retouch/f01s001-2--c1-1.png", hashlib.sha256(b"retouched").hexdigest(),
                       "stills/retouch/f01s001-2--c1-1.png")
        # a retouch made from other bytes, from another job, or retired never stands in for the pick
        assert cli._live_pick_retouch(_rec_with_retouch(root, "0" * 64), "film-01", "stills-aa", choice) is None
        assert cli._live_pick_retouch(_rec_with_retouch(root, sha), "film-01", "stills-bb", choice) is None
        assert cli._live_pick_retouch(_rec_with_retouch(root, sha, undone=True), "film-01", "stills-aa", choice) is None


def test_a_group_character_is_left_out_of_the_identity_gate_and_never_reads_as_not_run():
    import json
    with tempfile.TemporaryDirectory() as d:
        root = Path(d)
        (root / "specs").mkdir()
        (root / "specs" / "world-bible.json").write_text(json.dumps({"characters": {
            "neighbours": {"anchor": "none: a group, drawn together; no single face is anchored", "anchor_file": None},
            "crowd": {"identity": "group"},
            "kailas": {"anchor": "none yet", "anchor_file": None},
            "ganesh": {"anchor_file": {"path": "a.png", "sha256": "0" * 64, "face_box": [0, 0, 1, 1]}}}}))
        assert cli._group_characters(SimpleNamespace(root=root)) == {"neighbours", "crowd"}


def test_a_retouch_of_a_retouch_stands_for_the_film():
    """Retouch n+1 starts from n (film-recipe 13.2): the film must show the newest live link of the chain, not n."""
    with tempfile.TemporaryDirectory() as d:
        root = Path(d)
        sha = hashlib.sha256(b"the pick").hexdigest()
        choice = {"file": "stills/stills-aa/f01s001-2--c1.png", "sha256": sha}
        rec = _rec_with_retouch(root, sha)
        second = root / "stills" / "retouch" / "f01s001-2--c1-2.png"
        second.write_bytes(b"retouched twice")
        first_sha = rec.data["artifacts"][0]["sha256"]
        rec.data["artifacts"].append({
            "kind": "still_retouch", "path": "stills/retouch/f01s001-2--c1-2.png",
            "sha256": hashlib.sha256(b"retouched twice").hexdigest(),
            "meta": {"target": "film-01", "key": "f01s001-2--c1", "source_job_id": "stills-aa", "source_sha256": first_sha}})
        got = cli._live_pick_retouch(rec, "film-01", "stills-aa", choice)
        assert got[2] == "stills/retouch/f01s001-2--c1-2.png"
        rec.data["events"].append({"stage": "retouch", "result": "undone", "detail": {"path": got[2]}})
        assert cli._live_pick_retouch(rec, "film-01", "stills-aa", choice)[2] == "stills/retouch/f01s001-2--c1-1.png"
