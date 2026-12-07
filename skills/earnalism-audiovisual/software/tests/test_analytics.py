"""analytics: YouTube Studio CSV (varying columns, BOM, locale numbers) into the weekly report and ONE decision."""
import contextlib
import io
import json

from eav import analytics, cli


def run(*argv):
    out = io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
        code = cli.main([str(a) for a in argv])
    return code, out.getvalue()


HEAD = ("Content,Video title,Impressions,Impressions click-through rate (%),Views,Average view duration,"
        "Average percentage viewed (%),Subscribers gained,Format\n")


def csv_text(rows, head=HEAD, bom=True):
    body = "".join(",".join(str(c) for c in r) + "\n" for r in rows)
    return ("\ufeff" if bom else "") + head + "Total,,,,,,,,\n" + body


def video(i, ctr=5.0, views=1000, avd="0:04:00", pct=45.0, fmt="film"):
    return [f"v{i:02d}", f"Episode {i}", 20000, ctr, f'"{views:,}"', avd, pct, 3, fmt]


def test_numbers_and_durations():
    assert analytics.number("1,234") == 1234.0
    assert analytics.number("12,5") == 12.5
    assert analytics.number("1.234,5") == 1234.5
    assert analytics.number("3.5%") == 3.5
    assert analytics.number("1.234", comma_locale=True) == 1234.0 and analytics.number("1.5", comma_locale=True) == 1.5
    assert analytics.number("") is None and analytics.number("—") is None
    assert analytics.seconds("0:03:12") == 192.0 and analytics.seconds("3:12") == 192.0 and analytics.seconds("45") == 45.0


def test_bom_total_row_and_missing_columns():
    text = "\ufeffContent;Views;Average view duration\nTotal;10;\nabc;\"1.234\";0:01:00\n"
    videos, missing = analytics.parse(text)
    assert videos == [{"id": "abc", "title": None, "format": None, "impressions": None, "ctr": None, "views": 1234.0,
                       "pct_viewed": None, "subs": None, "avd_s": 60.0}]
    assert "ctr" in missing and "pct_viewed" in missing and "views" not in missing


def test_small_sample_is_noise_and_keeps():
    rep = analytics.report(csv_text([video(i) for i in range(1, 6)]))
    assert rep["schema"] == analytics.SCHEMA and len(rep["videos"]) == 5
    assert rep["small_sample"] and "noise" in rep["caution"]
    assert rep["decision"]["action"] == "keep" and "noise" in rep["decision"]["reason"]


def test_vanity_fingerprint():
    rows = [video(i) for i in range(1, 6)] + [video(9, views=50000, avd="0:00:12", pct=8.0)]
    rep = analytics.report(csv_text(rows), signups={"v01": 2})
    assert rep["vanity"] == [{"video": "v09", "why": "high views, short watch, no signups"}]
    assert analytics.report(csv_text(rows))["vanity"][0]["why"].endswith("signups unknown")


def test_one_decision_repackage_then_stop():
    rows = [video(i) for i in range(1, 11)] + [video(11, ctr=1.5, pct=60.0)]
    d = analytics.report(csv_text(rows))["decision"]
    assert d["action"] == "repackage" and d["target"] == "v11" and "title and thumbnail" in d["reason"]
    rows += [video(20 + i, pct=10.0, fmt="shorts-letterbox") for i in range(3)]
    d = analytics.report(csv_text(rows), signups={})["decision"]
    assert d["action"] == "stop" and d["target"] == "shorts-letterbox"
    plain = analytics.report(csv_text([video(i) for i in range(1, 12)]))["decision"]
    assert plain["action"] == "keep" and plain["target"] is None


def test_report_is_deterministic():
    text = csv_text([video(i) for i in range(1, 12)])
    assert analytics.report(text, week="2026-W49") == analytics.report(text, week="2026-W49")


def test_cli_smoke(tmp_path):
    p = tmp_path / "studio.csv"
    p.write_text(csv_text([video(i) for i in range(1, 4)]), encoding="utf-8")
    code, out = run("analytics", "--root", tmp_path / "root", "--csv", p, "--week", "2026-W49")
    assert code == 0, out
    assert "Caution:" in out and "Decision: keep" in out
    rep = json.loads((tmp_path / "root" / "make" / "analytics" / "2026-W49.json").read_text())
    assert len(rep["videos"]) == 3


def _studio(tmp_path, n):
    p = tmp_path / "studio.csv"
    p.write_text(csv_text([video(i) for i in range(1, n + 1)]), encoding="utf-8")
    return p


def _rows(root):
    return [json.loads(line) for line in (root / "decisions.jsonl").read_text(encoding="utf-8").splitlines() if line.strip()]


def test_record_writes_report_and_one_row(tmp_path):
    root = tmp_path / "root"
    root.mkdir()
    code, out = run("analytics", "--root", root, "--csv", _studio(tmp_path, 12), "--week", "2026-W49", "--record")
    assert code == 0, out
    path = root / "analytics" / "2026-W49.json"
    assert json.loads(path.read_text())["week"] == "2026-W49"
    rows = _rows(root)
    assert len(rows) == 1
    r = rows[0]
    assert r["kind"] == "other" and r["what"] == "analytics 2026-W49: keep" and r["evidence"] == str(path)
    assert {"at", "authority"} <= set(r) and "scene" not in r and "reviewer" not in r


def test_record_is_idempotent_per_week(tmp_path):
    root = tmp_path / "root"
    root.mkdir()
    # a damaged line and a blank line already in the log must not crash the read
    (root / "decisions.jsonl").write_text('{"kind": "tooling", "what": "x"}\n{not json\n\n[1]\n', encoding="utf-8")
    csv_path = _studio(tmp_path, 12)
    for _ in range(2):
        code, out = run("analytics", "--root", root, "--csv", csv_path, "--week", "2026-W49", "--record")
        assert code == 0, out
    lines = (root / "decisions.jsonl").read_text(encoding="utf-8").splitlines()
    assert sum('"analytics 2026-W49:' in ln for ln in lines) == 1 and len(lines) == 5
    assert "already recorded" in out
    code, out = run("analytics", "--root", root, "--csv", csv_path, "--week", "2026-W50", "--record")
    assert code == 0 and sum('"analytics 2026-W50:' in ln for ln in (root / "decisions.jsonl").read_text().splitlines()) == 1


def test_without_record_writes_nothing(tmp_path):
    root = tmp_path / "root"
    root.mkdir()
    code, out = run("analytics", "--root", root, "--csv", _studio(tmp_path, 12), "--week", "2026-W49")
    assert code == 0, out
    assert not (root / "decisions.jsonl").exists() and not (root / "analytics").exists()


def test_record_needs_a_week(tmp_path):
    root = tmp_path / "root"
    root.mkdir()
    code, out = run("analytics", "--root", root, "--csv", _studio(tmp_path, 12), "--record")
    assert code != 0 and "--week" in out
    assert not (root / "decisions.jsonl").exists() and not (root / "analytics").exists()


def test_under_ten_videos_row_says_noise_caution(tmp_path):
    root = tmp_path / "root"
    root.mkdir()
    code, out = run("analytics", "--root", root, "--csv", _studio(tmp_path, 4), "--week", "2026-W49", "--record")
    assert code == 0, out
    what = _rows(root)[0]["what"]
    assert what.startswith("analytics 2026-W49: keep") and "noise" in what and "4 video(s)" in what


def test_a_rerun_with_a_different_action_says_so_and_keeps_the_first_row(tmp_path):
    from eav import analytics
    root = tmp_path / "root"
    root.mkdir()
    rep = lambda action: {"week": "2026-W49", "decision": {"action": action}, "caution": None}
    first = analytics._record(root, rep("keep"), "2026-W49")
    assert first.startswith("Recorded in") and "keep" in first
    same = analytics._record(root, rep("keep"), "2026-W49")
    assert "no second row." in same and "decision changed" not in same
    changed = analytics._record(root, rep("retitle"), "2026-W49")
    assert "decision changed keep to retitle, first row kept" in changed
    lines = (root / "decisions.jsonl").read_text(encoding="utf-8").splitlines()
    assert len(lines) == 1 and "analytics 2026-W49: keep" in lines[0]
