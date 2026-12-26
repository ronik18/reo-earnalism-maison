"""Version 9, lane B (maker): what the drivers of this folder share. Nothing here accepts a clip."""
import hashlib
import json
import sys
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
EARTH = HERE.parent
ROOT = EARTH.parents[2]
MEDIA = EARTH / "media/composite-master-v24b"
DIAGRAM = EARTH / "media/diagram-master-v24b"
EDL = EARTH / "master-v23/edl/edl-v23-master.json"


def sha(p) -> str:
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def replaced(n: int) -> str:
    """The clip in use that this build replaces, as the version 8 EDL names it."""
    return next(s["source"] for s in json.loads(EDL.read_text(encoding="utf-8"))["shots"] if s["shot"] == n)


def stamp(manifest: Path, driver, change: str) -> None:
    m = json.loads(Path(manifest).read_text(encoding="utf-8"))
    m["replaces"] = replaced(m["shot"])
    m["v24b_driver"] = {"path": str(Path(driver).resolve().relative_to(ROOT)), "sha256": sha(driver), "change": change,
                        "state": "maker's build, not accepted"}
    Path(manifest).write_text(json.dumps(m, indent=1) + "\n", encoding="utf-8")
