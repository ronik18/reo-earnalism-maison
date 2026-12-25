"""Offline: synthetic reports in a temporary repository; the record is read by the release gate's own reader."""
import hashlib
import importlib.util
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import pytest

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("write_measurements_v23", HERE / "write_measurements.py")
W = importlib.util.module_from_spec(spec)
spec.loader.exec_module(W)
from eav import publication_contract as pc, releasegate as rg  # noqa: E402


def put(path, doc):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(doc if isinstance(doc, bytes) else json.dumps(doc).encode())
    return path


def reports(film, edl):
    check = {"note": "technical checks only; the independent whole-film review is still owed", "master": "m.mp4", "sha256": film,
             "R-F4": [{"check": "16:9", "pass": True, "detail": "1920:1080"}], "R-D3": {"duration_s": 555.125, "pass": True},
             "frames": {"found": 13323, "expected": 13323, "pass": True},
             "decode": {"found": 13323, "expected": 13323, "pass": True, "error": None},
             "boundaries": {"checked": 65, "no_visible_change": [], "min_diff": 1.0},
             "R-D1": {"intervals_over_6s": [], "count": 0}, "R-D4": {"pass": True}, "all_pass": True}
    rd4 = {"row": "R-D4", "source": "m.mp4", "source_sha256": film, "edl_sha256": edl, "substituted": {}, "stride": 1,
           "picture_frames": 13323, "pass_by_frame": True, "pass_whole_shots": True, "shots": []}
    return check, rd4


@pytest.fixture
def fx(tmp_path, monkeypatch):
    v = tmp_path / "production/audiovisual/earth-stops/master-v23"
    put(v / W.MASTER, b"SYNTHETIC master bytes")
    put(v / W.EDL, {"shots": []})
    film, edl = W.sha(v / W.MASTER), W.sha(v / W.EDL)
    check, rd4 = reports(film, edl)
    put(v / W.CHECK, check)
    put(v / W.RD4, rd4)
    monkeypatch.setattr(W, "V", v)
    monkeypatch.setattr(W, "REPO", tmp_path)
    return type("Fx", (), {"repo": tmp_path, "v": v, "film": film, "check": check, "rd4": rd4})


def gate_accepts(fx):
    out = fx.v / W.OUT
    reader = rg._Reader(fx.v.parent, fx.repo)
    check = pc._Check(reader, fx.film, [], datetime.now(timezone.utc))
    ref = {"path": "@repo/" + out.relative_to(fx.repo).as_posix(), "sha256": hashlib.sha256(out.read_bytes()).hexdigest()}
    return check.measurements("prove.verdict", ref, "panel")


def test_the_record_has_the_exact_keys_and_the_gate_accepts_it(fx):
    assert W.main() == 0
    doc = json.loads((fx.v / W.OUT).read_text())
    assert set(doc) == {"schema", "film_sha256", "result", "checks", "sources"}
    assert doc["schema"] == "eav.master-measurements/1" and doc["film_sha256"] == fx.film and doc["result"] == "PASS"
    assert all(set(c) == {"id", "result"} and c["result"] == "PASS" for c in doc["checks"])
    assert [c["id"].split()[0].rstrip(":") for c in doc["checks"]] == [
        "R-F4", "R-D3", "R-D1", "frame", "decode", "boundaries", "R-D4", "R-D4"]
    assert [s["path"] for s in doc["sources"]] == [
        f"@repo/production/audiovisual/earth-stops/master-v23/{n}" for n in (W.CHECK, W.RD4)]
    assert gate_accepts(fx)


def test_a_quiet_cut_leaves_boundaries_out(fx):
    fx.check["boundaries"]["no_visible_change"] = [{"shot": 27, "frame": 5336, "diff": 0.06}]
    put(fx.v / W.CHECK, fx.check)
    doc, left_out = W.record()
    assert not any(c["id"].startswith("boundaries") for c in doc["checks"])
    assert len(left_out) == 1 and "shot 27" in left_out[0]


@pytest.mark.parametrize("which, change", [
    ("check", {"sha256": "0" * 64}), ("check", {"all_pass": False}), ("check", {"refused": "no"}),
    ("check", {"R-F4": [{"check": "16:9", "pass": False}]}), ("check", {"R-F4": []}), ("check", {"R-D3": {"pass": False}}),
    ("check", {"frames": {"found": 13322, "pass": True}}), ("check", {"decode": {"found": 13323, "pass": False}}),
    ("check", {"R-D1": {"count": 1, "intervals_over_6s": [{}]}}), ("check", {"R-D4": {"pass": False}}),
    ("check", {"boundaries": None}), ("check", {"status": "HOLD"}),
    ("rd4", {"source_sha256": "0" * 64}), ("rd4", {"source_sha256": None}), ("rd4", {"edl_sha256": "0" * 64}),
    ("rd4", {"stride": 4}), ("rd4", {"substituted": {"7": "x"}}), ("rd4", {"pass_by_frame": False}),
    ("rd4", {"pass_whole_shots": "yes"}), ("rd4", {"verdict": "FAIL"}),
])
def test_refusals_write_nothing(fx, which, change):
    doc = getattr(fx, which)
    doc.update(change)
    put(fx.v / (W.CHECK if which == "check" else W.RD4), doc)
    assert W.main() == 1
    assert not (fx.v / W.OUT).exists()


@pytest.mark.parametrize("name", ["MASTER", "CHECK", "RD4", "EDL"])
def test_a_missing_file_is_refused(fx, name):
    (fx.v / getattr(W, name)).unlink()
    assert W.main() == 1 and not (fx.v / W.OUT).exists()


def test_a_changed_report_no_longer_passes_the_gate(fx):
    assert W.main() == 0
    put(fx.v / W.RD4, dict(fx.rd4, pass_by_frame=False))
    assert not gate_accepts(fx)
