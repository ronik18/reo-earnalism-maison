"""Repository checks (Task E4): ``repo.secrets``, ``deps.python``, ``deps.node`` and ``django.deploy``.

Local and read-only. ``repo.secrets`` reports file, line and pattern name only (``esm.secrets``).
Dependency audits run ``pip-audit`` and ``npm audit`` only when installed; offline, tool absent or
registry unreachable is ``not_run`` (with the lock-file changes since the baseline), never ``pass``.
``django.deploy`` runs ``manage.py check --deploy`` in a subprocess whose environment is built from
scratch: synthetic production values generated per run, nothing inherited, no real secret, no
reachable database (the host is under ``.invalid``). Standard library only; nothing is installed.
"""
import json
import os
import re
import secrets as _random
import subprocess
import sys
import tempfile
from pathlib import Path

from . import secrets as scanner

SKILL = Path(__file__).resolve().parents[2]
REPO_ROOT = next((p for p in SKILL.parents if (p / "AGENTS.md").is_file()), SKILL.parents[1])
BASELINE_REL = "skills/earnalism-security-monitor/references/baseline.json"
AUDIT_TIMEOUT = 300
DEPLOY_TIMEOUT = 180
MAX_LISTED = 10
NETWORK_HINTS = ("ENOTFOUND", "EAI_AGAIN", "ECONNREFUSED", "ECONNRESET", "ETIMEDOUT", "ENETUNREACH",
                 "EHOSTUNREACH", "E403", "E407", "ConnectionError", "NewConnectionError", "Max retries",
                 "Name or service not known", "Temporary failure in name resolution", "timed out",
                 "Network is unreachable", "ProxyError", "Tunnel connection failed")


def _result(check, status, summary, evidence=None):
    return {"id": check.id, "area": check.area, "severity": check.severity, "status": status,
            "summary": summary, "evidence": evidence or {},
            "needs": {"host": ", ".join(check.hosts) or None,
                      "credential": ", ".join(check.credentials) or None}}


def _root(ctx):
    return Path(ctx.get("repo_root") or REPO_ROOT)


# E4 fix round 2: the audit tools get PATH, HOME and the proxy settings only (plus the CA bundle path the
# proxy's TLS needs; a path, never a secret). Nothing else is inherited: no app or monitor credential.
CHILD_ENV_NAMES = ("PATH", "HOME", "HTTP_PROXY", "HTTPS_PROXY", "NO_PROXY", "ALL_PROXY",
                   "http_proxy", "https_proxy", "no_proxy", "all_proxy",
                   "SSL_CERT_FILE", "SSL_CERT_DIR", "REQUESTS_CA_BUNDLE", "NODE_EXTRA_CA_CERTS")


def _child_env():
    """Minimal environment for the audit tools: PATH, HOME, proxy and CA-bundle variables only."""
    return {k: os.environ[k] for k in CHILD_ENV_NAMES if k in os.environ}


def _network_failure(text):
    return any(hint in text for hint in NETWORK_HINTS)


# --- repo.secrets ------------------------------------------------------------------------------------

def repo_secrets(check, ctx):
    try:
        findings, stats = scanner.scan_repo(_root(ctx))
    except ValueError:
        return _result(check, "error", "secret-scan allow file is malformed", {"reason": "allow_file_invalid"})
    except (OSError, RuntimeError, subprocess.SubprocessError):
        return _result(check, "error", "git ls-files failed", {"reason": "git_unavailable"})
    listed = [{"file": f.path, "line": f.line, "pattern": f.pattern} for f in findings]
    evidence = {"stats": stats, "findings": listed, "patterns": list(scanner.PATTERN_NAMES)}
    if findings:
        shown = ", ".join(f"{f.path}:{f.line} ({f.pattern})" for f in findings[:MAX_LISTED])
        more = f" and {len(findings) - MAX_LISTED} more" if len(findings) > MAX_LISTED else ""
        return _result(check, "fail", f"{len(findings)} secret shape(s) in tracked files: {shown}{more}", evidence)
    return _result(check, "pass", f"no secret shapes in {stats['scanned']} scanned tracked files", evidence)


# --- lock changes since the baseline -----------------------------------------------------------------

def _git(root, *args):
    out = subprocess.run(["git", *args], cwd=str(root), capture_output=True, timeout=60)
    return out.stdout.decode("utf-8", "replace") if out.returncode == 0 else None


def baseline_commit(root):
    """The commit that last changed references/baseline.json: the reviewed dependency baseline."""
    sha = (_git(root, "log", "-1", "--format=%H", "--", BASELINE_REL) or "").strip()
    return sha if re.fullmatch(r"[0-9a-f]{40}", sha) else None


def _python_pins(text):
    pins = {}
    for raw in (text or "").splitlines():
        line = raw.split("#", 1)[0].strip()
        m = re.match(r"^([A-Za-z0-9][A-Za-z0-9._-]*)(?:\[[^\]]*\])?\s*==\s*([^\s;\\]+)", line)
        if m:
            pins[re.sub(r"[-_.]+", "-", m.group(1)).lower()] = m.group(2)
    return pins


def _node_pins(text):
    try:
        packages = json.loads(text or "{}").get("packages", {})
    except (ValueError, AttributeError):
        return {}
    return {name[len("node_modules/"):]: info.get("version") for name, info in packages.items()
            if name.startswith("node_modules/") and isinstance(info, dict) and not info.get("dev")}


def _diff(old, new):
    changes = []
    for name in sorted(set(old) | set(new)):
        if old.get(name) != new.get(name):
            changes.append({"package": name, "from": old.get(name), "to": new.get(name)})
    return changes


def lock_changes(root, lock, parse):
    sha = baseline_commit(root)
    current = root / lock
    if sha is None or not current.is_file():
        return {"baseline_commit": sha, "lock_file": lock, "lock_changes_since_baseline": None}
    old = _git(root, "show", f"{sha}:{lock}")
    changes = _diff(parse(old), parse(current.read_text(encoding="utf-8")))
    return {"baseline_commit": sha, "lock_file": lock, "lock_changes_since_baseline": changes}


def python_lock_changes(check, ctx):
    return lock_changes(_root(ctx), "requirements.lock", _python_pins)


def node_lock_changes(check, ctx):
    return lock_changes(_root(ctx), "package-lock.json", _node_pins)


# --- deps.python -------------------------------------------------------------------------------------

def deps_python(check, ctx):
    root = _root(ctx)
    if not (root / "requirements.lock").is_file():
        return _result(check, "error", "requirements.lock missing", {"reason": "lock_missing"})
    try:
        out = subprocess.run(["pip-audit", "-r", "requirements.lock", "--format", "json", "--progress-spinner", "off"],
                             cwd=str(root), capture_output=True, text=True, timeout=AUDIT_TIMEOUT, env=_child_env())
    except subprocess.TimeoutExpired:
        return _result(check, "not_run", "pip-audit timed out", {"reason": "timeout", **python_lock_changes(check, ctx)})
    except OSError:
        return _result(check, "not_run", "tool missing: pip-audit", {"reason": "tool_missing",
                                                                      **python_lock_changes(check, ctx)})
    try:
        data = json.loads(out.stdout)
    except ValueError:
        data = None
    if data is None:
        if _network_failure(out.stderr):
            return _result(check, "not_run", "pip-audit could not reach the advisory service",
                           {"reason": "host_unreachable", **python_lock_changes(check, ctx)})
        return _result(check, "error", f"pip-audit exited {out.returncode} without a JSON report",
                       {"reason": "audit_failed", "exit_code": out.returncode})
    deps = data.get("dependencies", []) if isinstance(data, dict) else data
    vulnerable = []
    for dep in deps if isinstance(deps, list) else []:
        vulns = dep.get("vulns") or []
        if vulns:
            vulnerable.append({"package": dep.get("name"), "version": dep.get("version"),
                               "ids": [v.get("id") for v in vulns],
                               "fix_versions": sorted({fv for v in vulns for fv in (v.get("fix_versions") or [])})})
    evidence = {"audited": len(deps) if isinstance(deps, list) else 0, "vulnerable": vulnerable}
    if vulnerable:
        names = ", ".join(f"{v['package']} {v['version']} ({', '.join(v['ids'])})" for v in vulnerable[:MAX_LISTED])
        return _result(check, "fail", f"{len(vulnerable)} vulnerable Python package(s): {names}", evidence)
    if not evidence["audited"]:
        return _result(check, "error", "pip-audit reported no dependencies", {"reason": "empty_report"})
    return _result(check, "pass", f"pip-audit: no known vulnerabilities in {evidence['audited']} pinned packages",
                   evidence)


# --- deps.node ---------------------------------------------------------------------------------------

AUDIT_FAIL_LEVELS = ("high", "critical")


def deps_node(check, ctx):
    root = _root(ctx)
    if not (root / "package-lock.json").is_file():
        return _result(check, "error", "package-lock.json missing", {"reason": "lock_missing"})
    try:
        out = subprocess.run(["npm", "audit", "--omit=dev", "--json"], cwd=str(root), capture_output=True,
                             text=True, timeout=AUDIT_TIMEOUT, env=_child_env())
    except subprocess.TimeoutExpired:
        return _result(check, "not_run", "npm audit timed out", {"reason": "timeout", **node_lock_changes(check, ctx)})
    except OSError:
        return _result(check, "not_run", "tool missing: npm", {"reason": "tool_missing", **node_lock_changes(check, ctx)})
    try:
        data = json.loads(out.stdout)
    except ValueError:
        data = None
    if not isinstance(data, dict) or "error" in data:
        err = data.get("error") if isinstance(data, dict) else None
        text = json.dumps(err) if err is not None else out.stderr
        if _network_failure(text) or _network_failure(out.stderr):
            return _result(check, "not_run", "npm audit could not reach the registry",
                           {"reason": "host_unreachable", **node_lock_changes(check, ctx)})
        return _result(check, "error", f"npm audit exited {out.returncode} without a report",
                       {"reason": "audit_failed", "exit_code": out.returncode})
    counts = (data.get("metadata") or {}).get("vulnerabilities")
    if not isinstance(counts, dict):
        return _result(check, "error", "npm audit report has no vulnerability counts", {"reason": "empty_report"})
    severe = []
    for name, info in sorted((data.get("vulnerabilities") or {}).items()):
        if isinstance(info, dict) and info.get("severity") in AUDIT_FAIL_LEVELS:
            severe.append({"package": name, "severity": info.get("severity"), "range": info.get("range")})
    evidence = {"counts": {k: counts.get(k, 0) for k in ("info", "low", "moderate", "high", "critical", "total")},
                "severe": severe}
    high = sum(int(counts.get(level) or 0) for level in AUDIT_FAIL_LEVELS)
    if high:
        names = ", ".join(f"{s['package']} ({s['severity']})" for s in severe[:MAX_LISTED]) or "see npm audit"
        return _result(check, "fail", f"npm audit: {high} high or critical production advisories: {names}", evidence)
    return _result(check, "pass", "npm audit: no high or critical production advisories", evidence)


# --- django.deploy -----------------------------------------------------------------------------------

WARNING_ID = re.compile(r"\(([a-z_]+(?:\.[a-z_]+)*\.[EWCI]\d{3})\)")
SITE = "theearnalism.com"


def django_python(root):
    """The project virtualenv's interpreter when it has Django, else this one; None when neither has it."""
    for candidate in (root / ".venv" / "bin" / "python", Path(sys.executable)):
        if not candidate.is_file():
            continue
        try:
            probe = subprocess.run([str(candidate), "-c", "import django"], capture_output=True, timeout=30,
                                   env={"PATH": "/usr/bin:/bin"})
        except (OSError, subprocess.SubprocessError):
            continue
        if probe.returncode == 0:
            return str(candidate)
    return None


def synthetic_env(home):
    """A production-shaped environment from scratch: random fake values, nothing inherited, no real host."""
    fake = lambda: _random.token_hex(32)  # noqa: E731  64 hex characters, new per run
    account = _random.token_hex(16)        # 32 hex, matches the R2 account regex
    db = "".join(("postgresql", "://", "synthetic:", fake(), "@db.invalid:5432/synthetic?sslmode=verify-full"))
    return {
        "PATH": "/usr/bin:/bin", "HOME": home, "LANG": "C.UTF-8", "PYTHONDONTWRITEBYTECODE": "1",
        "MAISON_ENV": "production", "DJANGO_SECRET_KEY": fake(), "ALLOWED_HOSTS": SITE,
        "CSRF_TRUSTED_ORIGINS": f"https://{SITE}", "PUBLIC_BASE_URL": f"https://{SITE}",
        "DATABASE_URL": db, "DATABASE_URL_UNPOOLED": db,
        "EMAIL_BACKEND": "django.core.mail.backends.smtp.EmailBackend", "EMAIL_HOST": "smtp.invalid",
        "EMAIL_PORT": "465", "EMAIL_HOST_USER": "synthetic", "EMAIL_HOST_PASSWORD": fake(),
        "EMAIL_FROM_ADDRESS": f"synthetic@{SITE}",
        "ORIGIN_SHARED_SECRET": fake(), "HEALTH_PROBE_SECRET": fake(),
        "MEDIA_STORAGE_BACKEND": "r2", "R2_ACCOUNT_ID": account, "R2_PRIVATE_BUCKET": "synthetic-private",
        "R2_APPLICATION_KEY_ID": "synthetic", "R2_APPLICATION_SECRET": fake(),
        "R2_UPLOAD_KEY_ID": "synthetic", "R2_UPLOAD_SECRET": fake(),
        "R2_PUBLIC_ASSET_HOST": "https://assets-maison.theearnalism.com", "STATIC_RELEASE_ID": fake(),
    }


def accepted_warnings(baseline):
    """Accepted ids from the baseline: entries are {"id", "reason"} objects (a bare id string is also read)."""
    ids = set()
    for entry in baseline.get("django_deploy_accepted_warnings") or []:
        ident = entry.get("id") if isinstance(entry, dict) else entry
        if isinstance(ident, str) and ident:
            ids.add(ident)
    return ids


def django_deploy(check, ctx):
    root = _root(ctx)
    if not (root / "manage.py").is_file():
        return _result(check, "error", "manage.py missing", {"reason": "manage_py_missing"})
    python = django_python(root)
    if python is None:
        return _result(check, "not_run", "tool missing: Django (no interpreter with Django installed)",
                       {"reason": "tool_missing", "missing": ["django"]})
    accepted = accepted_warnings(ctx["baseline"])
    with tempfile.TemporaryDirectory(prefix="esm-deploy-") as home:
        try:
            out = subprocess.run([python, "manage.py", "check", "--deploy"], cwd=str(root), capture_output=True,
                                 text=True, timeout=DEPLOY_TIMEOUT, env=synthetic_env(home))
        except subprocess.TimeoutExpired:
            return _result(check, "error", "manage.py check --deploy timed out", {"reason": "timeout"})
    text = out.stdout + "\n" + out.stderr
    ids = sorted(set(WARNING_ID.findall(text)))
    if out.returncode != 0 and not ids:
        exc = re.findall(r"^([A-Za-z_][\w.]*(?:Error|Exception|ImproperlyConfigured)):", out.stderr, re.M)
        return _result(check, "error", "settings refused the synthetic production environment",
                       {"reason": "settings_refused", "exception": exc[-1] if exc else None, "exit_code": out.returncode})
    errors = [i for i in ids if re.search(r"\.[EC]\d{3}$", i)]
    unaccepted = [i for i in ids if i not in accepted]
    evidence = {"warnings": ids, "accepted": sorted(accepted & set(ids)), "unaccepted": unaccepted,
                "errors": errors, "exit_code": out.returncode}
    if unaccepted or errors or out.returncode != 0:
        listed = ", ".join(unaccepted or errors) or f"exit {out.returncode}"
        return _result(check, "fail", f"check --deploy reports issues not in the baseline: {listed}", evidence)
    return _result(check, "pass", "check --deploy reports only baseline-accepted warnings"
                   + (f" ({', '.join(ids)})" if ids else " (none)"), evidence)


RUNNERS = {
    "repo.secrets": repo_secrets,
    "deps.python": deps_python,
    "deps.node": deps_node,
    "django.deploy": django_deploy,
}
# Extra evidence merged into a not_run result for offline runs or an absent tool (spec 9.2).
NOT_RUN_EVIDENCE = {
    "deps.python": python_lock_changes,
    "deps.node": node_lock_changes,
}
