#!/usr/bin/env python3
"""The eav.master-measurements/1 record of master V24, written after release_build.sh has passed.

    python3 -B write_measurements.py

It reads the master, records/check-master-v24.json (check_master.py, from run_master.py --build), records/rd4-v24.json
(measure_rd4.py) and the edit list, measures nothing itself, and writes records/measurements-v24.json.  It writes nothing
and exits non-zero when a file is missing, a report is about another film or another edit list, or a value is not a pass.

R-D1 is the frame-difference aid, not the judge (the report says so).  check_master.py gives `boundaries` no pass or
fail; it is listed only when every shot start shows a visible change, and left out, with the shots printed, otherwise.
"""
import hashlib
import json
import sys
from pathlib import Path

sys.dont_write_bytecode = True
V = Path(__file__).resolve().parent
REPO = V.parents[3]
sys.path.insert(0, str(Path(__file__).resolve().parents[4] / "skills/earnalism-audiovisual/software"))
from eav import publication_contract as pc  # noqa: E402

FRAMES = 13323
MASTER = "media/private-master-v24.mp4"
CHECK = "records/check-master-v24.json"
RD4 = "records/rd4-v24.json"
EDL = "edl/edl-v24-master.json"
OUT = "records/measurements-v24.json"


class Refused(Exception):
    pass


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def need(ok, why):
    if not ok:
        raise Refused(why)


def report(path):
    """(parsed report, its sha256), from the same bytes."""
    need(path.is_file(), f"{path.name} is missing")
    raw = path.read_bytes()
    try:
        doc = json.loads(raw.decode("utf-8"))
    except ValueError:
        raise Refused(f"{path.name} is not JSON")
    need(isinstance(doc, dict), f"{path.name} is not a report")
    need(not pc.status_refusals(doc), f"{path.name} holds a status that is not PASS")
    return doc, hashlib.sha256(raw).hexdigest()


def passed(node):
    return isinstance(node, dict) and node.get("pass") is True


def record():
    """(the record, what was left out); Refused when it cannot be written."""
    for name in (MASTER, EDL):
        need((V / name).is_file(), f"{Path(name).name} is missing")
    film = sha(V / MASTER)
    check, check_sha = report(V / CHECK)
    rd4, rd4_sha = report(V / RD4)
    checks, left_out = [], []

    def add(ident, ok, source):
        need(ok, f"{source}: {ident} is not a pass")
        checks.append({"id": ident, "result": "PASS"})

    try:
        need(check.get("sha256") == film, f"{Path(CHECK).name} is about another film")
        need("refused" not in check and check.get("all_pass") is True, f"{Path(CHECK).name}: all_pass is not true")
        need(passed(check.get("R-D4")), f"{Path(CHECK).name}: the R-D4 plan tally is not a pass")
        rows = check.get("R-F4")
        add("R-F4", isinstance(rows, list) and bool(rows) and all(passed(r) for r in rows), Path(CHECK).name)
        add("R-D3", passed(check.get("R-D3")), Path(CHECK).name)
        aid = check["R-D1"]
        add("R-D1 frame-difference aid: no static interval over 6 s",
            aid["count"] == 0 and aid["intervals_over_6s"] == [], Path(CHECK).name)
        add("frame count", passed(check.get("frames")) and check["frames"]["found"] == FRAMES, Path(CHECK).name)
        add("decode", passed(check.get("decode")) and check["decode"]["found"] == FRAMES, Path(CHECK).name)
        edges = check["boundaries"]
        quiet = edges["no_visible_change"]
        if quiet == [] and edges["checked"] > 0:
            add("boundaries: a visible change at every shot start", True, Path(CHECK).name)
        else:
            left_out.append("boundaries (no visible change at the start of shot "
                            + ", ".join(str(x["shot"]) for x in quiet) + "; the report gives it no pass or fail)")

        need(rd4.get("row") == "R-D4" and rd4.get("source_sha256") == film, f"{Path(RD4).name} is about another film")
        need(rd4.get("edl_sha256") == sha(V / EDL), f"{Path(RD4).name} was measured on another edit list")
        need(rd4.get("stride") == 1 and rd4.get("substituted") == {} and rd4.get("picture_frames") == FRAMES,
             f"{Path(RD4).name} is not a measure of every frame of the built master")
        add("R-D4 by frame", rd4.get("pass_by_frame") is True, Path(RD4).name)
        add("R-D4 whole shots", rd4.get("pass_whole_shots") is True, Path(RD4).name)
    except (KeyError, TypeError) as e:
        raise Refused(f"a report does not have the expected shape ({type(e).__name__}: {e})")

    sources = [{"path": "@repo/" + (V / name).relative_to(REPO).as_posix(), "sha256": digest}
               for name, digest in ((CHECK, check_sha), (RD4, rd4_sha))]
    return {"schema": pc.PANEL_MEASURES, "film_sha256": film, "result": "PASS", "checks": checks,
            "sources": sources}, left_out


def main():
    try:
        doc, left_out = record()
    except Refused as e:
        print(f"REFUSED: {e}; nothing was written")
        return 1
    out = V / OUT
    out.write_text(json.dumps(doc, indent=1) + "\n", encoding="utf-8")
    for line in left_out:
        print("LEFT OUT:", line)
    print(f"wrote {out.name}: film {doc['film_sha256']}, {len(doc['checks'])} checks, record sha256 {sha(out)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
