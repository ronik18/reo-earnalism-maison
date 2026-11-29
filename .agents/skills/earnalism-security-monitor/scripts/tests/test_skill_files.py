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


class MonitorStubTests(unittest.TestCase):
    def test_offline_run_reports_every_check_not_run_never_pass(self):
        with tempfile.TemporaryDirectory() as out:
            run = _monitor("--trigger", "manual", "--offline", "--out", out)
            self.assertEqual(run.returncode, 0, run.stderr)
            reports = list(Path(out).glob("security-monitor-*.json"))
            self.assertEqual(len(reports), 1)
            report = json.loads(reports[0].read_text(encoding="utf-8"))
        self.assertEqual(report["schema_version"], 1)
        self.assertEqual(report["trigger"], "manual")
        self.assertEqual({c["id"] for c in report["checks"]}, SPEC_CHECKS)
        for check in report["checks"]:
            self.assertEqual(check["status"], "not_run", check["id"])
            self.assertEqual(set(check), {"id", "area", "severity", "status", "summary", "evidence", "needs"})
        self.assertEqual(report["counts"]["pass"], 0)
        self.assertEqual(report["counts"]["not_run"], len(SPEC_CHECKS))
        self.assertEqual(report["score"], 100)

    def test_after_deploy_report_name_and_ids(self):
        with tempfile.TemporaryDirectory() as out:
            run = _monitor("--trigger", "after_deploy", "--deploy-id", "dep-abc123",
                           "--commit", "0" * 40, "--only", "repo.secrets,headers.csp", "--offline",
                           "--out", out)
            self.assertEqual(run.returncode, 0, run.stderr)
            reports = list(Path(out).glob("security-monitor-*-after-deploy-dep-abc123.json"))
            self.assertEqual(len(reports), 1)
            report = json.loads(reports[0].read_text(encoding="utf-8"))
        self.assertEqual(report["deploy_id"], "dep-abc123")
        self.assertEqual(report["commit"], "0" * 40)
        self.assertEqual([c["id"] for c in report["checks"]], ["headers.csp", "repo.secrets"])

    def test_unknown_check_id_is_monitor_error(self):
        run = _monitor("--trigger", "manual", "--only", "no.such.check", "--offline")
        self.assertEqual(run.returncode, 2)

    def test_score_and_exit_code_rules(self):
        sys.path.insert(0, str(SKILL / "scripts"))
        try:
            import monitor
        finally:
            sys.path.remove(str(SKILL / "scripts"))

        def result(sev, status):
            return {"id": "x", "area": "live", "severity": sev, "status": status, "summary": "",
                    "evidence": {}, "needs": {}}
        self.assertEqual(monitor.score([result("critical", "fail"), result("high", "fail"),
                                        result("medium", "fail"), result("low", "fail"),
                                        result("critical", "not_run")]), 60)
        self.assertEqual(monitor.score([result("critical", "fail")] * 5), 0)
        self.assertEqual(monitor.exit_code([result("medium", "fail"), result("high", "not_run")]), 0)
        self.assertEqual(monitor.exit_code([result("high", "fail")]), 1)
        self.assertEqual(monitor.exit_code([result("critical", "fail"), result("low", "pass")]), 1)
        # An errored check is not a pass and not a confirmed failure: listed, alerted, exit unchanged.
        self.assertEqual(monitor.exit_code([result("critical", "error")]), 0)


if __name__ == "__main__":
    unittest.main()
