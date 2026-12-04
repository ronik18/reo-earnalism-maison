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
