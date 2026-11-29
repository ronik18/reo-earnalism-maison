"""Repository checks (Task E4): secret scan, dependency audits and the Django deploy check.

Secret values exist only in tests/fixtures/repo/fake_secrets.txt (synthetic, listed in its allow file);
this file reads them from there and never prints one: every assertion about a value uses a message
that names the pattern, not the value. Audit tools are replaced by fake subprocess results; the one
real subprocess is ``manage.py check --deploy`` under synthetic values, skipped when Django is absent.
"""
import contextlib
import copy
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

SCRIPTS = Path(__file__).resolve().parents[1]
FIXTURES = Path(__file__).resolve().parent / "fixtures" / "repo"
sys.path.insert(0, str(SCRIPTS))
import monitor  # noqa: E402
from esm import repo, secrets  # noqa: E402

BASELINE = json.loads((SCRIPTS.parent / "references" / "baseline.json").read_text(encoding="utf-8"))
REPO = repo.REPO_ROOT
REAL_RUN = subprocess.run
FIXTURE_LINES = (FIXTURES / "fake_secrets.txt").read_text(encoding="utf-8").splitlines()
ANNOTATION = re.compile(r"\s+# expect: ([a-z0-9_]+)$")
# (fixture line, pattern name) for every line of fake_secrets.txt annotated "# expect: <pattern>".
EXPECTED = {(number, m.group(1)) for number, line in enumerate(FIXTURE_LINES, 1)
            for m in [ANNOTATION.search(line)] if m}


def fixture_values():
    """The fake secret strings, read from the fixture (so no secret shape lives in this source file)."""
    values = []
    for line in FIXTURE_LINES:
        line = ANNOTATION.sub("", line)
        if line.startswith("#"):
            continue
        if line.startswith("AGE-"):
            values.append(line)
        elif "://" in line:
            values.append(line.split("://", 1)[1].split("@", 1)[0].split(":", 1)[1])  # the URL password
        elif "Bearer " in line:
            values.append(line.split("Bearer ", 1)[1])
        elif "=" in line:
            values.append(line.split("=", 1)[1])
    return [v for v in values if len(v) >= 12]


def ctx(**extra):
    return {"offline": False, "baseline": copy.deepcopy(BASELINE), "trigger": "manual", "deploy_id": None,
            "commit": None, **extra}


def git_repo(files):
    """A throwaway git repository holding ``files`` ({relative path: bytes}), all tracked."""
    tmp = tempfile.mkdtemp(prefix="esm-repo-")
    for rel, data in files.items():
        path = Path(tmp) / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
    REAL_RUN(["git", "init", "-q"], cwd=tmp, check=True)
    REAL_RUN(["git", "add", "-A"], cwd=tmp, check=True)
    return tmp


def completed(stdout="", stderr="", returncode=0):
    return subprocess.CompletedProcess(args=[], returncode=returncode, stdout=stdout, stderr=stderr)


def fake_run(answer):
    """Replace one tool's subprocess call; git (lock-change evidence) still runs for real."""
    calls = []

    def run(args, *a, **kw):
        if args and args[0] == "git":
            return REAL_RUN(args, *a, **kw)
        calls.append((args, kw))
        return answer
    return run, calls


class SecretScannerTests(unittest.TestCase):
    def test_scanner_finds_each_pattern_without_echoing_value(self):
        text = (FIXTURES / "fake_secrets.txt").read_bytes()
        tmp = git_repo({"config/leak.txt": text, f"{secrets.FIXTURE_PREFIXES[0]}fake_secrets.txt": text})
        self.addCleanup(shutil.rmtree, tmp)
        found = {(f.line, f.pattern) for f in secrets.scan_text("x", text.decode())}
        self.assertEqual(found, EXPECTED)
        self.assertEqual({name for _, name in EXPECTED}, set(secrets.PATTERN_NAMES))
        out, err = io.StringIO(), io.StringIO()
        with mock.patch.object(repo, "REPO_ROOT", Path(tmp)), contextlib.redirect_stdout(out), \
                contextlib.redirect_stderr(err):
            code = monitor.main(["--trigger", "manual", "--only", "repo.secrets", "--offline"])
            result = monitor.run_check(monitor.BY_ID["repo.secrets"], ctx(repo_root=tmp))
        self.assertEqual(code, 1)
        self.assertEqual(result["status"], "fail")
        listed = {(f["file"], f["line"], f["pattern"]) for f in result["evidence"]["findings"]}
        # Only the copy outside the fixture directory is reported; the allow list covers the fixture copy.
        self.assertEqual(listed, {("config/leak.txt", line, name) for line, name in EXPECTED})
        self.assertEqual(result["evidence"]["stats"]["allowed"], len(EXPECTED))
        first = min(EXPECTED)
        self.assertIn(f"config/leak.txt:{first[0]} ({first[1]})", result["summary"])
        emitted = out.getvalue() + err.getvalue() + json.dumps(result)
        for number, value in enumerate(fixture_values(), 1):
            self.assertFalse(value in emitted, f"fixture value #{number} was echoed")
            for part in re.findall(r"[A-Za-z0-9]{12,}", value):
                self.assertFalse(part in emitted, f"part of fixture value #{number} was echoed")

    def test_symbol_password_and_lookalike_domain_are_reported(self):
        # E4 fix round 2: a "$" or "{" inside a literal password, and db.notexample.com, are findings.
        cases = [n for n, line in enumerate(FIXTURE_LINES, 1)
                 if "neon.tech" in line and ("$" in line or "{" in line) or "notexample" in line]
        self.assertEqual(len(cases), 3)
        for number in cases:
            self.assertIn((number, "postgres_url_with_password"), EXPECTED)
            hits = secrets.scan_text("x", FIXTURE_LINES[number - 1])
            self.assertEqual([f.pattern for f in hits], ["postgres_url_with_password"], f"fixture line {number}")

    def test_prefixed_provider_names_are_reported(self):
        for name in ("BACKUP_R2_SECRET", "MAISON_R2_SECRET", "CLOUDFLARE_R2_SECRET_ACCESS_KEY", "MONITOR_CLOUDFLARE_TOKEN"):
            number = next(n for n, line in enumerate(FIXTURE_LINES, 1) if line.startswith(name + "="))
            self.assertTrue(secrets.scan_text("x", FIXTURE_LINES[number - 1]), f"{name} (fixture line {number}) missed")

    def test_clean_shapes_are_not_reported(self):
        self.assertEqual(secrets.scan_text("clean.txt", (FIXTURES / "clean.txt").read_text(encoding="utf-8")), [])

    def test_binary_and_large_files_are_skipped(self):
        text = (FIXTURES / "fake_secrets.txt").read_bytes()
        tmp = git_repo({"blob.bin": b"\0\1\2" + text, "big.txt": text + b"x" * (secrets.MAX_BYTES + 1)})
        self.addCleanup(shutil.rmtree, tmp)
        findings, stats = secrets.scan_repo(tmp)
        self.assertEqual(findings, [])
        self.assertEqual((stats["skipped_binary"], stats["skipped_large"], stats["scanned"]), (1, 1, 0))

    def test_allow_list_cannot_reach_outside_fixtures(self):
        allow = {("fake_secrets.txt", "render_api_key")}
        inside = secrets.Finding(f"{secrets.FIXTURE_PREFIXES[1]}fake_secrets.txt", 14, "render_api_key")
        outside = secrets.Finding("billing/fake_secrets.txt", 14, "render_api_key")
        self.assertTrue(secrets.allowed(inside, allow))
        self.assertFalse(secrets.allowed(outside, allow))
        with tempfile.TemporaryDirectory() as tmp:
            for bad in ("../billing/x.txt render_api_key", "x.txt no_such_pattern", "x.txt"):
                path = Path(tmp) / "allow"
                path.write_text(bad + "\n", encoding="utf-8")
                with self.assertRaises(ValueError):
                    secrets.load_allow(path)

    def test_fixture_allow_file_covers_every_fixture_finding(self):
        allow = secrets.load_allow()
        found = secrets.scan_text("fake_secrets.txt", (FIXTURES / "fake_secrets.txt").read_text(encoding="utf-8"))
        self.assertEqual({(f.path, f.pattern) for f in found}, allow)

    def test_scanner_clean_on_repository(self):
        findings, stats = secrets.scan_repo(REPO)
        self.assertGreater(stats["scanned"], 0)
        listed = ", ".join(f"{f.path}:{f.line} ({f.pattern})" for f in findings)
        self.assertEqual(len(findings), 0, f"secret shapes in tracked files (values not shown): {listed}")


class DependencyAuditTests(unittest.TestCase):
    def run_check(self, check_id, which, answer=None, **extra):
        run, calls = fake_run(answer if answer is not None else completed())
        with mock.patch("shutil.which", side_effect=lambda tool: which), mock.patch.object(repo.subprocess, "run", run):
            out = monitor.run_check(monitor.BY_ID[check_id], ctx(**extra))
        return out, calls

    def test_pip_audit_absent_is_not_run(self):
        out, calls = self.run_check("deps.python", None)
        self.assertEqual(out["status"], "not_run")
        self.assertEqual(out["evidence"]["reason"], "tool_missing")
        self.assertIn("lock_changes_since_baseline", out["evidence"])
        self.assertIsInstance(out["evidence"]["lock_changes_since_baseline"], list)
        self.assertEqual(calls, [])

    def test_offline_audits_are_not_run_with_lock_changes(self):
        for check_id, lock in (("deps.python", "requirements.lock"), ("deps.node", "package-lock.json")):
            out, calls = self.run_check(check_id, "/usr/bin/tool", offline=True)
            self.assertEqual(out["status"], "not_run", check_id)
            self.assertEqual(out["evidence"]["reason"], "offline")
            self.assertEqual(out["evidence"]["lock_file"], lock)
            self.assertIn("lock_changes_since_baseline", out["evidence"])
            self.assertEqual(calls, [])

    def test_pip_audit_vulnerability_fails_and_clean_passes(self):
        report = {"dependencies": [{"name": "django", "version": "5.2.19",
                                    "vulns": [{"id": "PYSEC-0000-0", "fix_versions": ["5.2.20"]}]},
                                   {"name": "idna", "version": "3.20", "vulns": []}], "fixes": []}
        out, calls = self.run_check("deps.python", "/usr/bin/pip-audit", completed(json.dumps(report), returncode=1))
        self.assertEqual(out["status"], "fail")
        self.assertEqual(out["evidence"]["vulnerable"][0]["ids"], ["PYSEC-0000-0"])
        self.assertEqual(calls[0][0][:5], ["pip-audit", "-r", "requirements.lock", "--format", "json"])
        report["dependencies"][0]["vulns"] = []
        out, _ = self.run_check("deps.python", "/usr/bin/pip-audit", completed(json.dumps(report)))
        self.assertEqual(out["status"], "pass")

    def test_pip_audit_unreachable_is_not_run(self):
        out, _ = self.run_check("deps.python", "/usr/bin/pip-audit",
                                completed("", "ConnectionError: Max retries exceeded", returncode=1))
        self.assertEqual(out["status"], "not_run")
        self.assertEqual(out["evidence"]["reason"], "host_unreachable")
        self.assertIn("lock_changes_since_baseline", out["evidence"])

    def test_npm_audit_high_fails(self):
        report = {"vulnerabilities": {"left-pad": {"severity": "high", "range": "<1.3.1"}},
                  "metadata": {"vulnerabilities": {"info": 0, "low": 0, "moderate": 0, "high": 1, "critical": 0,
                                                   "total": 1}}}
        out, calls = self.run_check("deps.node", "/usr/bin/npm", completed(json.dumps(report), returncode=1))
        self.assertEqual(out["status"], "fail")
        self.assertEqual(out["evidence"]["severe"], [{"package": "left-pad", "severity": "high", "range": "<1.3.1"}])
        self.assertEqual(calls[0][0], ["npm", "audit", "--omit=dev", "--json"])
        self.assertFalse(any(k.startswith("MONITOR_") for k in calls[0][1]["env"]))

    def test_audit_tools_get_a_minimal_environment(self):
        inherited = {"MONITOR_PROBE_SECRET": "inherited-sentinel", "DATABASE_URL": "inherited-sentinel",
                     "PADDLE_API_KEY": "inherited-sentinel", "HTTPS_PROXY": "http://proxy.invalid:3128",
                     "PATH": "/usr/bin:/bin", "HOME": "/home/monitor"}
        with mock.patch.dict(os.environ, inherited, clear=True):
            env = repo._child_env()
        self.assertEqual(env, {"HTTPS_PROXY": "http://proxy.invalid:3128", "PATH": "/usr/bin:/bin",
                               "HOME": "/home/monitor"})

    def test_npm_audit_moderate_passes_and_unreachable_is_not_run(self):
        report = {"vulnerabilities": {}, "metadata": {"vulnerabilities": {"moderate": 2, "high": 0, "critical": 0}}}
        out, _ = self.run_check("deps.node", "/usr/bin/npm", completed(json.dumps(report)))
        self.assertEqual(out["status"], "pass")
        error = {"error": {"code": "ENOTFOUND", "summary": "request to registry failed"}}
        out, _ = self.run_check("deps.node", "/usr/bin/npm", completed(json.dumps(error), returncode=1))
        self.assertEqual(out["status"], "not_run")
        error = {"error": {"code": "EUNKNOWN", "summary": "something else"}}
        out, _ = self.run_check("deps.node", "/usr/bin/npm", completed(json.dumps(error), returncode=1))
        self.assertEqual(out["status"], "error")


DEPLOY_OUTPUT = ("System check identified some issues:\n\nWARNINGS:\n"
                 "?: (security.W005) You have not set the SECURE_HSTS_INCLUDE_SUBDOMAINS setting to True.\n"
                 "?: (security.W021) You have not set the SECURE_HSTS_PRELOAD setting to True.\n\n"
                 "System check identified 2 issues (0 silenced).\n")


class DjangoDeployTests(unittest.TestCase):
    def run_deploy(self, answer, accepted=()):
        run, calls = fake_run(answer)
        baseline = copy.deepcopy(BASELINE)
        baseline["django_deploy_accepted_warnings"] = list(accepted)
        sentinel = {"MONITOR_PROBE_SECRET": "inherited-probe-sentinel", "DJANGO_SECRET_KEY": "inherited-key-sentinel",
                    "DATABASE_URL": "inherited-db-sentinel"}
        with mock.patch.object(repo, "django_python", return_value="/fake/python"), \
                mock.patch.object(repo.subprocess, "run", run), mock.patch.dict(os.environ, sentinel):
            out = monitor.run_check(monitor.BY_ID["django.deploy"], {**ctx(), "baseline": baseline})
        return out, calls

    def test_django_deploy_check_runs_with_synthetic_env(self):
        out, calls = self.run_deploy(completed("", DEPLOY_OUTPUT))
        args, kw = calls[0]
        self.assertEqual(args, ["/fake/python", "manage.py", "check", "--deploy"])
        self.assertEqual(kw["cwd"], str(REPO))
        env = kw["env"]
        self.assertEqual(env["MAISON_ENV"], "production")
        self.assertEqual(env["ALLOWED_HOSTS"], "theearnalism.com")
        self.assertEqual(env["MEDIA_STORAGE_BACKEND"], "r2")
        self.assertRegex(env["R2_ACCOUNT_ID"], r"^[a-f0-9]{32}$")
        self.assertEqual(env["EMAIL_BACKEND"], "django.core.mail.backends.smtp.EmailBackend")
        self.assertTrue(env["EMAIL_HOST"].endswith(".invalid"))
        for name in ("DJANGO_SECRET_KEY", "ORIGIN_SHARED_SECRET", "HEALTH_PROBE_SECRET", "STATIC_RELEASE_ID"):
            self.assertRegex(env[name], r"^[0-9a-f]{64}$", name)
        self.assertIn("@db.invalid:", env["DATABASE_URL"])
        self.assertFalse(any("sentinel" in v for v in env.values()), "an inherited value reached the child")
        self.assertFalse(any(k.startswith("MONITOR_") for k in env))
        self.assertEqual(out["status"], "fail")
        self.assertEqual(out["evidence"]["unaccepted"], ["security.W005", "security.W021"])
        out, _ = self.run_deploy(completed("", DEPLOY_OUTPUT), accepted=("security.W005", "security.W021"))
        self.assertEqual(out["status"], "pass")
        reasoned = [{"id": "security.W005", "reason": "r"}, {"id": "security.W021", "reason": "r"}]
        out, _ = self.run_deploy(completed("", DEPLOY_OUTPUT), accepted=reasoned)
        self.assertEqual(out["status"], "pass")
        self.assertEqual(out["evidence"]["accepted"], ["security.W005", "security.W021"])

    def test_settings_refusal_is_error_and_check_error_fails(self):
        refused = completed("", "Traceback ...\ndjango.core.exceptions.ImproperlyConfigured: x\n", returncode=1)
        out, _ = self.run_deploy(refused)
        self.assertEqual(out["status"], "error")
        self.assertEqual(out["evidence"]["exception"], "django.core.exceptions.ImproperlyConfigured")
        failed = completed("", "ERRORS:\n?: (security.E100) DEFAULT_HASHING_ALGORITHM\n", returncode=1)
        out, _ = self.run_deploy(failed, accepted=("security.E100",))
        self.assertEqual(out["status"], "fail")
        self.assertEqual(out["evidence"]["errors"], ["security.E100"])

    def test_baseline_accepted_warnings_carry_reasons(self):
        entries = BASELINE["django_deploy_accepted_warnings"]
        self.assertEqual(repo.accepted_warnings(BASELINE), {"security.W005", "security.W021"})
        for entry in entries:
            self.assertRegex(entry["id"], r"^[a-z_.]+\.[WI]\d{3}$")
            self.assertIn("owner decision", entry["reason"])
            self.assertIn("docs/OWNER_TASKS.md", entry["reason"])

    def test_django_absent_is_not_run(self):
        with mock.patch.object(repo, "django_python", return_value=None):
            out = monitor.run_check(monitor.BY_ID["django.deploy"], ctx())
        self.assertEqual(out["status"], "not_run")
        self.assertEqual(out["evidence"]["reason"], "tool_missing")

    @unittest.skipUnless(repo.django_python(REPO), "Django is not installed for this checkout")
    def test_real_deploy_check_under_synthetic_env(self):
        out = monitor.run_check(monitor.BY_ID["django.deploy"], ctx())
        self.assertIn(out["status"], ("pass", "fail"), out["summary"])
        for warning in out["evidence"]["warnings"]:
            self.assertRegex(warning, r"^[a-z_.]+\.[EWCI]\d{3}$")


if __name__ == "__main__":
    unittest.main()
