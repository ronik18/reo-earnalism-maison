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
