"""The skill text: frontmatter, references, stop conditions, baseline, check registry and the byte-identical mirror."""
import json
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SKILL = Path(__file__).resolve().parents[2]
REPO = next(p for p in SKILL.parents if (p / "AGENTS.md").is_file())
CANONICAL = REPO / "skills" / "earnalism-security-monitor"
MIRROR = REPO / ".agents" / "skills" / "earnalism-security-monitor"
MONITOR = SKILL / "scripts" / "monitor.py"
REFERENCES = ("checks.md", "baseline.json", "alerts.md", "autofix.md",
              "hosts-and-credentials.md", "after-deploy.md")
STOP_CONDITIONS = ("probe region unavailable", "credential missing", "provider write attempted",
                   "secret found", "critical finding")
BASELINE_KEYS = ("hosts", "headers", "csp", "cookies", "robots_disallow", "summary_expected",
                 "neon_roles", "render", "cloudflare", "payments", "django_deploy_accepted_warnings",
                 "thresholds")
# Spec 9.2: every check the monitor owns.
SPEC_CHECKS = {"tls.cert", "headers.core", "headers.csp", "cookies", "robots.sitemap",
               "access.anonymous", "access.origin_bypass", "access.private_bucket", "grant.expiry",
               "ratelimit.respond", "summary.flags", "summary.activity", "render.deploy",
               "neon.roles", "neon.endpoints", "cf.zone", "pay.razorpay", "pay.paddle", "gh.ci",
               "gh.alerts", "gh.branch", "repo.secrets", "deps.python", "deps.node",
               "django.deploy", "repo.sw", "cost.r2_ops"}


def _frontmatter(text: str) -> dict:
    m = re.match(r"---\n(.*?)\n---\n", text, re.S)
    if not m:
        raise AssertionError("SKILL.md has no frontmatter")
    out = {}
    for line in m.group(1).splitlines():
        key, _, value = line.partition(":")
        out[key.strip()] = value.strip()
    return out


def _files(root: Path) -> dict:
    return {p.relative_to(root).as_posix(): p for p in sorted(root.rglob("*"))
            if p.is_file() and "__pycache__" not in p.parts}


def _checks_md_ids() -> set:
    text = (SKILL / "references" / "checks.md").read_text(encoding="utf-8")
    return set(re.findall(r"^\| `([a-z0-9_]+\.[a-z0-9_.]+|cookies)` \|", text, re.M))


def _monitor(*args):
    return subprocess.run([sys.executable, str(MONITOR), *args], capture_output=True, text=True,
                          timeout=60, cwd=str(REPO))


class SkillFileTests(unittest.TestCase):
    def setUp(self):
        self.text = (SKILL / "SKILL.md").read_text(encoding="utf-8")

    def test_skill_frontmatter(self):
        fm = _frontmatter(self.text)
        self.assertEqual(fm["name"], "earnalism-security-monitor")
        self.assertTrue(fm["description"].startswith(
            "Use when running the Earnalism security monitor (daily or after a deploy)"))
        self.assertLessEqual(len(fm["description"]), 1024)
        self.assertLess(len(self.text.splitlines()), 200)

    def test_references_exist_and_are_linked(self):
        for name in REFERENCES:
            self.assertTrue((SKILL / "references" / name).is_file(), name)
            self.assertIn(f"references/{name}", self.text, name)

    def test_stop_conditions_named(self):
        low = self.text.lower()
        for phrase in STOP_CONDITIONS:
            self.assertIn(phrase, low, phrase)

    def test_read_only_rules_stated(self):
        low = self.text.lower()
        for phrase in ("never deploy", "get", "not_run", "never pass"):
            self.assertIn(phrase, low, phrase)

    def test_baseline_parses_with_all_keys(self):
        data = json.loads((SKILL / "references" / "baseline.json").read_text(encoding="utf-8"))
        for key in BASELINE_KEYS:
            self.assertIn(key, data, key)

    def test_baseline_offline_and_video_rules(self):
        # Preflight S4: video download must stay off; offline text/audio is accepted only when the
        # summary carries the encrypted, account-bound offline marker (Task A6), 30-day cap.
        expected = json.loads((SKILL / "references" / "baseline.json").read_text(
            encoding="utf-8"))["summary_expected"]
        self.assertIs(expected["features"]["video_download"], False)
        self.assertNotIn("offline_text_audio", expected["features"])
        rule = expected["offline_text_audio_requires"]
        self.assertEqual(rule["offline_storage"], "encrypted_account_bound")
        self.assertEqual(rule["offline_licence_max_days"], 30)

    def test_baseline_urgent_alert_severities(self):
        data = json.loads((SKILL / "references" / "baseline.json").read_text(encoding="utf-8"))
        self.assertEqual(data["thresholds"]["urgent_severities"], ["critical", "high"])
        alerts = (SKILL / "references" / "alerts.md").read_text(encoding="utf-8").lower()
        self.assertIn("push", alerts)
        self.assertIn("email", alerts)

    def test_checks_md_matches_spec_and_monitor_registry(self):
        documented = _checks_md_ids()
        self.assertEqual(documented, SPEC_CHECKS)
        listed = _monitor("--list")
        self.assertEqual(listed.returncode, 0, listed.stderr)
        registered = {line.split()[0] for line in listed.stdout.splitlines() if line.strip()}
        self.assertEqual(documented - registered, set())
        self.assertEqual(registered - documented, set())

    def test_mirror_identical(self):
        canon, mirror = _files(CANONICAL), _files(MIRROR)
        self.assertTrue(canon, "canonical skill folder is empty")
        self.assertFalse(MIRROR.is_symlink(), "mirror must be a real copy, as earnalism-audiovisual")
        self.assertEqual(sorted(canon), sorted(mirror))
        for rel, path in canon.items():
            self.assertEqual(path.read_bytes(), mirror[rel].read_bytes(), rel)
            self.assertEqual(path.stat().st_mode & 0o777, mirror[rel].stat().st_mode & 0o777, rel)


class MonitorStubTests(unittest.TestCase):
    def test_offline_run_reports_every_check_not_run_never_pass(self):
        # Local repository checks (E4: repo.secrets, django.deploy; E2: repo.sw) still run offline; every network
        # check is not_run, and the run stays incomplete, never healthy.
        local = {c.id for c in _monitor_module().REGISTRY if not c.network and c.run is not None}
        self.assertTrue({"repo.secrets", "django.deploy", "repo.sw"} <= local)
        with tempfile.TemporaryDirectory() as out:
            run = _monitor("--trigger", "manual", "--offline", "--out", out)
            reports = list(Path(out).glob("security-monitor-*.json"))
            self.assertEqual(len(reports), 1)
            report = json.loads(reports[0].read_text(encoding="utf-8"))
        failed = any(c["status"] == "fail" for c in report["checks"])
        # Root ruling (E1 fix round 1): exit 1 on any measured failure, else 2 for an incomplete run.
        self.assertEqual(run.returncode, 1 if failed else 2, run.stderr)
        if not failed:
            self.assertIn("incomplete", run.stderr)
        self.assertEqual(report["schema_version"], 1)
        self.assertEqual(report["trigger"], "manual")
        self.assertEqual({c["id"] for c in report["checks"]}, SPEC_CHECKS)
        for check in report["checks"]:
            self.assertEqual(set(check), {"id", "area", "severity", "status", "summary", "evidence", "needs"})
            if check["id"] in local:
                self.assertIn(check["status"], ("pass", "fail", "error"), check["id"])
            else:
                self.assertEqual(check["status"], "not_run", check["id"])
        measured = sum(1 for c in report["checks"] if c["status"] in ("pass", "fail"))
        self.assertEqual(report["counts"]["not_run"], len(SPEC_CHECKS) - len(local))
        self.assertEqual(report["status"], "incomplete")
        self.assertEqual(report["coverage"], round(measured / len(SPEC_CHECKS), 4))
        # Only the local checks are measured offline (E2's repo.sw is the one high-severity local check).
        local_high = sum(1 for c in report["checks"] if c["id"] in local and c["severity"] == "high")
        self.assertEqual(report["coverage_by_severity"]["high"]["measured"], local_high)
        self.assertNotIn("No action needed", run.stdout)
        self.assertIn(f"Incomplete: {measured} of {len(SPEC_CHECKS)} checks ran", run.stdout)
        self.assertIn("Not checked", run.stdout)
        self.assertLessEqual(len(run.stdout.strip().splitlines()), 12)

    def test_after_deploy_report_name_and_ids(self):
        with tempfile.TemporaryDirectory() as out:
            run = _monitor("--trigger", "after_deploy", "--deploy-id", "dep-abc123",
                           "--commit", "0" * 40, "--only", "deps.node,headers.csp", "--offline",
                           "--out", out)
            self.assertEqual(run.returncode, 2, run.stderr)
            reports = list(Path(out).glob("security-monitor-*-after-deploy-dep-abc123.json"))
            self.assertEqual(len(reports), 1)
            report = json.loads(reports[0].read_text(encoding="utf-8"))
        self.assertEqual(report["deploy_id"], "dep-abc123")
        self.assertEqual(report["commit"], "0" * 40)
        self.assertEqual([c["id"] for c in report["checks"]], ["headers.csp", "deps.node"])

    def test_unknown_check_id_is_monitor_error(self):
        run = _monitor("--trigger", "manual", "--only", "no.such.check", "--offline")
        self.assertEqual(run.returncode, 2)
        self.assertIn("monitor error", run.stderr)


def _monitor_module():
    sys.path.insert(0, str(SKILL / "scripts"))
    try:
        import monitor
    finally:
        sys.path.remove(str(SKILL / "scripts"))
    return monitor


def _r(sev, status, id="x"):
    return {"id": id, "area": "live", "severity": sev, "status": status, "summary": "s",
            "evidence": {}, "needs": {}}


class ScoreAndExitTests(unittest.TestCase):
    def setUp(self):
        self.m = _monitor_module()

    def _report(self, results):
        m = self.m
        return {"started_at": "2026-11-29T00:00:00Z", "trigger": "daily", "deploy_id": None,
                "score": m.score(results), "previous_score": None, "status": m.run_status(results),
                "coverage": m.coverage(results), "checks": results, "alerts": m.alerts(results)}

    def test_score_counts_measured_checks_only(self):
        m = self.m
        # pass critical (25) + fail high (10): 25/35 of the measured weight; not_run and error excluded.
        self.assertEqual(m.score([_r("critical", "pass"), _r("high", "fail"),
                                  _r("critical", "not_run"), _r("high", "error")]), 71)
        self.assertEqual(m.score([_r("critical", "fail")] * 5), 0)
        self.assertEqual(m.score([_r("low", "pass")]), 100)
        self.assertIsNone(m.score([_r("critical", "not_run"), _r("low", "error")]))

    def test_all_not_run_is_incomplete_exit_2_without_healthy_wording(self):
        m = self.m
        results = [_r(sev, "not_run", f"c{i}") for i, sev in enumerate(SEVERITIES_ALL)]
        self.assertEqual(m.run_status(results), "incomplete")
        self.assertEqual(m.coverage(results), 0.0)
        self.assertEqual(m.exit_code(results), 2)
        text = m.alert_text(self._report(results))
        self.assertNotIn("No action needed", text)
        self.assertIn("Incomplete: 0 of 4 checks ran (coverage 0%)", text)
        self.assertIn("urgent c0, c1; c2, c3", text)

    def test_critical_error_is_exit_2(self):
        m = self.m
        results = [_r("critical", "error", "a")] + [_r("low", "pass", f"p{i}") for i in range(9)]
        self.assertEqual(m.coverage(results), 0.9)
        self.assertEqual(m.run_status(results), "incomplete")
        self.assertEqual(m.exit_code(results), 2)
        self.assertNotIn("No action needed", m.alert_text(self._report(results)))

    def test_high_not_run_is_exit_2_even_with_high_coverage(self):
        m = self.m
        results = [_r("high", "not_run", "a")] + [_r("medium", "pass", f"p{i}") for i in range(9)]
        self.assertEqual(m.exit_code(results), 2)

    def test_low_coverage_is_exit_2(self):
        m = self.m
        results = [_r("low", "pass", "a")] + [_r("low", "not_run", f"n{i}") for i in range(2)]
        self.assertEqual(m.run_status(results), "incomplete")
        self.assertEqual(m.exit_code(results), 2)

    def test_measured_failure_with_not_run_is_exit_1(self):
        m = self.m
        self.assertEqual(m.exit_code([_r("medium", "fail"), _r("critical", "not_run")]), 1)
        self.assertEqual(m.exit_code([_r("low", "fail")] + [_r("low", "not_run")] * 5), 1)
        self.assertEqual(m.exit_code([_r("high", "fail"), _r("low", "pass")]), 1)

    def test_complete_clean_run_is_exit_0_coverage_1(self):
        m = self.m
        results = [_r(sev, "pass", f"c{i}") for i, sev in enumerate(SEVERITIES_ALL)]
        self.assertEqual(m.coverage(results), 1.0)
        self.assertEqual(m.run_status(results), "complete")
        self.assertEqual(m.exit_code(results), 0)
        self.assertEqual(m.score(results), 100)
        self.assertEqual(m.coverage_by_severity(results)["critical"],
                         {"measured": 1, "total": 1, "coverage": 1.0})
        self.assertIn("No action needed — score 100", m.alert_text(self._report(results)))

    def test_alert_capped_at_twelve_lines_keeping_report_path(self):
        m = self.m
        results = [_r("low", "fail", f"f{i}") for i in range(20)]
        text = m.alert_text(self._report(results), "docs/evidence/x.json").splitlines()
        self.assertLessEqual(len(text), 12)
        self.assertEqual(text[-1], "Report: docs/evidence/x.json")
        self.assertIn("more lines in the report", text[-2])


SEVERITIES_ALL = ("critical", "high", "medium", "low")


if __name__ == "__main__":
    unittest.main()
