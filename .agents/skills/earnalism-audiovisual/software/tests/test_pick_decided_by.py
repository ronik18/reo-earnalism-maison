"""cmd_pick records who decided (decided_by) in the pick file and the pick event; old picks carry no author."""
import argparse
import json

from PIL import Image

from eav import cli
from eav.record import Record


def make_job(root, key="s1-1", cands=(1, 2, 3), job_id="stills-0001", scenes=None):
    """A bare record with one imported stills job holding <key>--cN.png candidates (no Colab, no gate)."""
    rec = Record.create(root, "t", {})
    out = root / "stills" / job_id
    out.mkdir(parents=True)
    for c in cands:
        Image.new("RGB", (16, 16), (10 * c, 0, 0)).save(out / f"{key}--c{c}.png")
    rec.event("cli", "job_target", {"job_id": job_id, "target": "film-01", "kind": "stills",
                                    **({"scenes": scenes} if scenes else {})})
    (root / "jobs" / job_id).mkdir(parents=True)
    nb = root / "jobs" / job_id / "nb.ipynb"
    nb.write_text("{}")
    rec.add_artifact("colab_job", nb, {"job_id": job_id, "job_kind": "stills", "forecast_units": 0.0,
                                       "month": "2026-11", "inputs_zip": f"jobs/{job_id}/inputs.zip",
                                       "manifest": f"jobs/{job_id}/build-manifest.json"})
    rec.event("import", "accepted", {"job_id": job_id})
    return job_id


def pick(root, job, choices, **extra):
    path = root / "choices.json"
    path.write_text(json.dumps(choices))
    ns = argparse.Namespace(root=root, job=job, choices=path, override=None, override_fail=None, **extra)
    cli.cmd_pick(ns)
    arts = [a for a in Record.load(root).data["artifacts"] if a["kind"] == "stills_pick"]
    return arts[-1], json.loads((root / arts[-1]["path"]).read_text())


def test_pick_file_records_decided_by(tmp_path):
    job = make_job(tmp_path)
    art, doc = pick(tmp_path, job, {"s1-1": 2}, decided_by="root-autonomous")
    assert doc["decided_by"] == "root-autonomous"
    events = [e for e in Record.load(tmp_path).data["events"] if e["stage"] == "pick"]
    assert events[-1]["detail"]["decided_by"] == "root-autonomous"
    assert doc["choices"]["s1-1"]["candidate"] == 2


def test_pick_without_decided_by_is_unchanged(tmp_path):
    job = make_job(tmp_path)
    art, doc = pick(tmp_path, job, {"s1-1": 2})
    assert "decided_by" not in doc and "decided_by" not in art["meta"]
    events = [e for e in Record.load(tmp_path).data["events"] if e["stage"] == "pick"]
    assert "decided_by" not in events[-1]["detail"]


def test_decided_by_none_is_the_same_as_absent(tmp_path):
    job = make_job(tmp_path)
    art, doc = pick(tmp_path, job, {"s1-1": 3}, decided_by=None)
    assert "decided_by" not in doc


def test_old_pick_file_without_author_still_used(tmp_path):
    job = make_job(tmp_path)
    pick(tmp_path, job, {"s1-1": 1})
    rec = Record.load(tmp_path)
    assert cli._latest_pick(rec, job)["s1-1"]["candidate"] == 1
