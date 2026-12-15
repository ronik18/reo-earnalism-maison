"""benchmark: observed reference targets (never proven) compared with a film's measured metrics: pass, fail or not_run."""
import contextlib
import copy
import io
import json

from eav import benchmark, cli, retention

from tests.test_retention import good_input, plans


def run(*argv):
    out = io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
        code = cli.main([str(a) for a in argv])
    return code, out.getvalue()


def test_reference_file_valid_observed_and_unproven():
    doc = benchmark.load()
    assert benchmark.validate(doc) == []
    assert all(t["source"] == "observed" and t["proven"] is False for t in doc["targets"])
    assert {t["id"] for t in doc["targets"]} == {"shot_length", "music_ducks_under_voice", "device_per_concept",
                                                 "chapter_interval", "cold_open", "stated_promise", "rehook_spacing",
                                                 "next_episode_pointer", "parallax_depth", "ambience_bed"}
    t = {t["id"]: t for t in doc["targets"]}
    assert t["shot_length"]["band"] == [2, 6] and t["chapter_interval"]["band"] == [180, 360]
    assert t["cold_open"]["max"] == 15 and t["stated_promise"]["max"] == 50 and t["rehook_spacing"]["max"] == 180
    bad = copy.deepcopy(doc)
    bad["targets"][0]["proven"] = True
    assert any("proven false" in e for e in benchmark.validate(bad))


def test_compare_pass_fail_not_run():
    bench = benchmark.load()
    rows = {r["id"]: r["status"] for r in benchmark.compare(bench, {
        "shot_seconds": [3.0, 4.0, 5.0, 9.0], "music_ducks_under_voice": False, "cold_open_at_s": 12.0,
        "chapter_gaps_s": [240.0, 100.0], "longest_beat_gap_s": 170.0})}
    assert rows == {"shot_length": "pass", "music_ducks_under_voice": "fail", "device_per_concept": "not_run",
                    "chapter_interval": "fail", "cold_open": "pass", "stated_promise": "not_run",
                    "rehook_spacing": "pass", "next_episode_pointer": "not_run",
                    "parallax_depth": "not_run", "ambience_bed": "not_run"}


def test_measure_reads_the_retention_plan_and_qc(tmp_path):
    root = tmp_path / "root"
    retention.write(root, retention.plan(good_input(), plans()))
    (root / "qc").mkdir()
    (root / "qc" / "report.json").write_text(json.dumps({"items": {"film-01": {"gates": {"margin": {
        "f01s001": {"music_ok": True}, "f01s002": {"music_ok": True}}}}}}))
    m = benchmark.measure(root, "film-01")
    assert m["cold_open_at_s"] == 2.0 and m["promise_at_s"] == 40.0 and m["chapter_gaps_s"] == [240.0]
    assert m["music_ducks_under_voice"] is True and m["next_episode_pointer"] is True
    assert m["concepts_without_device"] == 0 and len(m["shot_seconds"]) == 18
    rep = benchmark.report(root, "film-01")
    st = {r["id"]: r["status"] for r in rep["targets"]}
    shot = next(r for r in rep["targets"] if r["id"] == "shot_length")
    assert st["shot_length"] == "pass" and "6 outside" in shot["measured"]   # median 4 s; the 112 s river shots are named
    assert st["cold_open"] == st["stated_promise"] == st["next_episode_pointer"] == "pass"
    assert "predicts nothing" in rep["note"]
    assert benchmark.measure(tmp_path / "empty", "film-01") == {k: None for k in m}


def test_cli_smoke(tmp_path):
    root = tmp_path / "root"
    retention.write(root, retention.plan(good_input(), plans()))
    metrics = tmp_path / "m.json"
    metrics.write_text(json.dumps({"shot_seconds": [3, 4, 5], "music_ducks_under_voice": True,
                                   "parallax_share": 0.8, "ambience_share": 1.0}))
    code, out = run("benchmark", "--root", root, "--film", "film-01", "--metrics", metrics)
    assert code == 0, out
    assert "observed, not proven" in out
    rep = json.loads((root / "make" / "benchmark" / "film-01.json").read_text())
    assert rep["summary"]["fail"] == 0 and rep["summary"]["not_run"] == 0


def test_min_targets_pass_and_fail():
    bench = benchmark.load()
    rows = {r["id"]: r["status"] for r in benchmark.compare(bench, {"parallax_share": 0.75, "ambience_share": 0.5})}
    assert rows["parallax_depth"] == "pass" and rows["ambience_bed"] == "fail"
