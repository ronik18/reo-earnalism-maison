"""preflight: read-only disk, stale-pick and ungated-stills checks (no media, no network)."""
import os
from collections import namedtuple

from eav import preflight

Usage = namedtuple("Usage", "total used free")


def _usage(free_gb):
    return lambda _p: Usage(250 * 10**9, 250 * 10**9 - int(free_gb * 10**9), int(free_gb * 10**9))


def _title(tmp_path):
    root = tmp_path / "title"
    (root / "picks").mkdir(parents=True)
    (root / "film" / "film-01").mkdir(parents=True)
    return root


def _touch(p, t=None, text="x"):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text)
    if t is not None:
        os.utime(p, (t, t))
    return p


def test_disk_low_and_enough():
    low = preflight.check_disk("/", 5.0, _usage(3.1))
    assert not low["ok"] and "3.1 GB" in low["message"]
    assert preflight.check_disk("/", 5.0, _usage(5.0))["ok"]


def test_ungated_stills_counts_only_images_without_a_gate_file(tmp_path):
    s = tmp_path / "stills"
    _touch(s / "job1" / "a-1--c1.png")
    _touch(s / "job1" / "a-1--c1.gate.json")
    _touch(s / "job1" / "a-2--c1.png")                      # no gate file
    _touch(s / "job1" / "a-2--c1.faces.png")                # a face-gate side file is not a still
    _touch(s / "job1" / "a-2--c1.face.json")
    _touch(s / "job1" / "a-2--mask.png")                    # a mask is not a still
    r = preflight.ungated_stills(s)
    assert r == {"folders": {"job1": ["a-2--c1"]}, "total": 1, "images": 2}
    assert preflight.ungated_stills(tmp_path / "nope")["total"] == 0


def test_newer_than_cut_warns_only_for_files_after_the_cut(tmp_path):
    root = _title(tmp_path)
    assert preflight.newer_than_cut(root) == []             # no cut yet
    _touch(root / "film" / "film-01" / "film-01.mp4", 1_000_000)
    _touch(root / "picks" / "old.pick-1.json", 999_000)
    _touch(root / "picks" / "new.pick-1.json", 1_000_000 + 7200)
    _touch(root / "picks" / "gate-overrides.json", 1_000_000 + 9000)    # an override does not change the cut
    late = preflight.newer_than_cut(root)
    assert late == [("picks/new.pick-1.json", 2.0)]


def test_run_ok_warns_and_strict_gates(tmp_path):
    root = _title(tmp_path)
    _touch(root / "stills" / "j" / "k-1--c1.png")
    r = preflight.run(root, usage=_usage(40))
    assert r["ok"] and any("no .gate.json" in w for w in r["warnings"])
    strict = preflight.run(root, strict_gates=True, usage=_usage(40))
    assert not strict["ok"] and any("no .gate.json" in p for p in strict["problems"])
    full = preflight.run(root, usage=_usage(2))
    assert not full["ok"] and "re-render" in full["problems"][0]


def test_scratch_over_limit_warns_and_hard_links_count_once(tmp_path):
    big = tmp_path / "scratch"
    a = _touch(big / "a.bin", text="y" * 2000)
    os.link(a, big / "b.bin")
    assert 0.0000019 < preflight.dir_gb(big) < 0.0000021     # one 2000-byte file, not two
    root = _title(tmp_path)
    orig = preflight.SCRATCH_WARN_GB
    preflight.SCRATCH_WARN_GB = 0.0000001
    try:
        r = preflight.run(root, scratch=[str(big)], usage=_usage(40))
    finally:
        preflight.SCRATCH_WARN_GB = orig
    assert any("scratch:" in w for w in r["warnings"])


def test_main_exit_codes(tmp_path, capsys, monkeypatch):
    root = _title(tmp_path)
    monkeypatch.setattr(preflight.shutil, "disk_usage", _usage(40))
    assert preflight.main(["--root", str(root)]) == 0
    monkeypatch.setattr(preflight.shutil, "disk_usage", _usage(1))
    assert preflight.main(["--root", str(root)]) == 1
    assert "PROBLEM" in capsys.readouterr().out
