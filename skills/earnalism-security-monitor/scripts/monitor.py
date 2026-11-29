#!/usr/bin/env python3
"""Earnalism security monitor: command-line entry point.

Read-only. Never deploys, never changes provider settings, GET-only provider calls. Every check in
references/checks.md is registered here; a check without its credential, host or tool, or one whose
implementation has not landed yet, reports ``not_run`` and never ``pass``.

Exit codes: 1 any measured check failed (takes precedence); 2 incomplete run (coverage below 50% or a
critical/high check not_run or error) or monitor error; 0 only for a complete run with no failures.
Standard library only.
"""
import argparse
import datetime as _dt
import json
import os
import re
import shutil
import subprocess
import sys
import uuid
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from esm import live, providers, repo  # noqa: E402

SKILL = Path(__file__).resolve().parents[1]
BASELINE = SKILL / "references" / "baseline.json"
STATUSES = ("pass", "fail", "not_run", "error")
SEVERITIES = ("critical", "high", "medium", "low")
WEIGHTS = {"critical": 25, "high": 10, "medium": 4, "low": 1}
URGENT = ("critical", "high")
TRIGGERS = ("daily", "after_deploy", "manual")


class MonitorError(Exception):
    """Bad input or a refused operation: exit 2."""


class Check:
    __slots__ = ("id", "area", "severity", "hosts", "credentials", "tools", "network", "task", "run")

    def __init__(self, id, area, severity, hosts, credentials=(), tools=(), network=True, task="", run=None):
        assert severity in SEVERITIES, severity
        self.id, self.area, self.severity = id, area, severity
        self.hosts, self.credentials, self.tools = tuple(hosts), tuple(credentials), tuple(tools)
        self.network, self.task, self.run = network, task, run


SITE, ASSETS, ORIGIN = "theearnalism.com", "assets-maison.theearnalism.com", "reo-earnalism-maison-qa.onrender.com"
PROBE = ("MONITOR_PROBE_SECRET",)
MEMBER = ("MONITOR_MEMBER_EMAIL", "MONITOR_MEMBER_PASSWORD")

# Order follows references/checks.md. Runners are attached below: E2's live, summary and service-worker
# checks from esm.live.RUNNERS, E3's provider checks from esm.providers.RUNNERS and E4's repository
# checks from esm.repo.RUNNERS. A check without a runner reports not_run.
REGISTRY = (
    Check("tls.cert", "live", "high", (SITE, ASSETS), task="E2"),
    Check("headers.core", "live", "high", (SITE,), task="E2"),
    Check("headers.csp", "live", "high", (SITE,), task="E2"),
    Check("cookies", "live", "high", (SITE,), task="E2"),
    Check("robots.sitemap", "live", "medium", (SITE,), task="E2"),
    Check("access.anonymous", "live", "critical", (SITE,), task="E2"),
    Check("access.origin_bypass", "live", "critical", (ORIGIN,), task="E2"),
    Check("access.private_bucket", "live", "critical", ("<account>.r2.cloudflarestorage.com",), task="E2"),
    Check("grant.expiry", "live", "high", (SITE,), MEMBER, task="E2"),
    Check("ratelimit.respond", "live", "medium", (SITE,), task="E2"),
    Check("summary.flags", "app", "high", (SITE,), PROBE, task="E2"),
    Check("summary.activity", "app", "medium", (SITE,), PROBE, task="E2"),
    Check("render.deploy", "render", "high", ("api.render.com",), ("MONITOR_RENDER_API_KEY",), task="E3"),
    # neon.roles also reads runtime_role_is_owner from the app summary (S30: the Neon API shows no role attributes).
    Check("neon.roles", "neon", "high", ("console.neon.tech", SITE), ("MONITOR_NEON_API_KEY",) + PROBE, task="E3"),
    Check("neon.endpoints", "neon", "medium", ("console.neon.tech",), ("MONITOR_NEON_API_KEY",), task="E3"),
    Check("cf.zone", "cloudflare", "high", ("api.cloudflare.com",), ("MONITOR_CLOUDFLARE_TOKEN",), task="E3"),
    Check("cost.r2_ops", "cost", "medium", ("api.cloudflare.com",), ("MONITOR_CLOUDFLARE_TOKEN",), task="E3"),
    Check("pay.razorpay", "payments", "high", (SITE,), PROBE, task="E3"),
    # pay.paddle reads paddle.enabled from the app summary; MONITOR_PADDLE_API_KEY is needed only when the
    # baseline turns Paddle on (Root ruling, E3 fix round 1), and its absence is then not_run.
    Check("pay.paddle", "payments", "high", (SITE, "api.paddle.com", "sandbox-api.paddle.com"), PROBE, task="E3"),
    Check("gh.ci", "github", "medium", ("api.github.com",), tools=("gh",), task="E3"),
    Check("gh.alerts", "github", "high", ("api.github.com",), tools=("gh",), task="E3"),
    Check("gh.branch", "github", "low", ("api.github.com",), tools=("gh",), task="E3"),
    Check("repo.secrets", "repo", "critical", (), network=False, task="E4"),
    Check("deps.python", "repo", "high", ("pypi.org", "api.osv.dev"), tools=("pip-audit",), task="E4"),
    Check("deps.node", "repo", "high", ("registry.npmjs.org",), tools=("npm",), task="E4"),
    Check("django.deploy", "repo", "medium", (), network=False, task="E4"),
    Check("repo.sw", "repo", "high", (), network=False, task="E2"),
)
BY_ID = {check.id: check for check in REGISTRY}
for _check in REGISTRY:
    _check.run = (live.RUNNERS.get(_check.id) or providers.RUNNERS.get(_check.id) or repo.RUNNERS.get(_check.id)
                  or _check.run)


def result(check, status, summary, evidence=None, credential=None):
    assert status in STATUSES, status
    return {"id": check.id, "area": check.area, "severity": check.severity, "status": status,
            "summary": summary, "evidence": evidence or {},
            "needs": {"host": ", ".join(check.hosts) or None,
                      "credential": credential if credential is not None else (", ".join(check.credentials) or None)}}


def run_check(check, ctx):
    """Run one check; an offline or tool-missing not_run gains the check's extra evidence (deps.*)."""
    out = _run_check(check, ctx)
    extra = repo.NOT_RUN_EVIDENCE.get(check.id)
    if extra and out["status"] == "not_run" and out["evidence"].get("reason") in ("offline", "tool_missing"):
        try:
            out["evidence"].update(extra(check, ctx))
        except Exception:  # Evidence is best effort; the status stays not_run either way.
            out["evidence"]["lock_changes_since_baseline"] = None
    return out


def _run_check(check, ctx):
    """Run one check. Missing prerequisites give not_run; values of credentials are never read here."""
    if ctx["offline"] and check.network:
        return result(check, "not_run", "offline run: network check skipped", {"reason": "offline"})
    missing = [name for name in check.credentials if not os.environ.get(name)]
    if missing:
        hosts = ", ".join(check.hosts) or "local"
        return result(check, "not_run", f"credential missing: {', '.join(missing)} for {hosts}",
                      {"reason": "credential_missing", "missing": missing}, ", ".join(missing))
    absent = [tool for tool in check.tools if shutil.which(tool) is None]
    if absent:
        return result(check, "not_run", f"tool missing: {', '.join(absent)}",
                      {"reason": "tool_missing", "missing": absent})
    if check.run is None:
        return result(check, "not_run", f"not implemented yet (Task {check.task})",
                      {"reason": "not_implemented", "task": check.task})
    try:
        out = check.run(check, ctx)
    except MonitorError:
        raise
    except providers.ProviderRefused as exc:  # Stop condition "provider write attempted": never retried.
        raise MonitorError(f"provider write attempted: {exc}") from None
    except Exception as exc:  # A crashing check is an error result, never a pass.
        return result(check, "error", f"check raised {type(exc).__name__}", {"reason": "exception"})
    if out.get("status") not in STATUSES:
        return result(check, "error", "check returned an invalid status", {"reason": "invalid_status"})
    return out


MEASURED = ("pass", "fail")
MIN_COVERAGE = 0.5


def score(results):
    """Weighted pass share over measured checks only (not_run and error are excluded); None if none measured."""
    measured = [r for r in results if r["status"] in MEASURED]
    possible = sum(WEIGHTS[r["severity"]] for r in measured)
    if not possible:
        return None
    passed = sum(WEIGHTS[r["severity"]] for r in measured if r["status"] == "pass")
    return round(100 * passed / possible)


def coverage(results):
    total = len(results)
    return round(sum(1 for r in results if r["status"] in MEASURED) / total, 4) if total else 0.0


def coverage_by_severity(results):
    out = {}
    for sev in SEVERITIES:
        group = [r for r in results if r["severity"] == sev]
        measured = sum(1 for r in group if r["status"] in MEASURED)
        out[sev] = {"measured": measured, "total": len(group),
                    "coverage": round(measured / len(group), 4) if group else None}
    return out


def run_status(results):
    """complete only when at least half the checks ran and every critical/high check was measured."""
    if coverage(results) < MIN_COVERAGE:
        return "incomplete"
    if any(r["severity"] in URGENT and r["status"] not in MEASURED for r in results):
        return "incomplete"
    return "complete"


def exit_code(results):
    """1 any measured failure (takes precedence); 2 incomplete run; 0 complete run with no failures."""
    if any(r["status"] == "fail" for r in results):
        return 1
    return 2 if run_status(results) == "incomplete" else 0


def counts(results):
    return {status: sum(1 for r in results if r["status"] == status) for status in STATUSES}


def alerts(results):
    order = {sev: i for i, sev in enumerate(SEVERITIES)}
    failed = sorted((r for r in results if r["status"] == "fail"), key=lambda r: order[r["severity"]])
    return [{"severity": r["severity"], "text": f"{r['id']}: {r['summary']}",
             "action": "see references/alerts.md", "urgent": r["severity"] in URGENT} for r in failed]


def _git_head():
    try:
        out = subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True, timeout=10,
                             cwd=str(SKILL))
    except (OSError, subprocess.SubprocessError):
        return None
    sha = out.stdout.strip()
    return sha if out.returncode == 0 and re.fullmatch(r"[0-9a-f]{40}", sha) else None


def _previous_score(out_dir, exclude, started_at):
    """Score of the most recent earlier report (by its started_at), whatever its file name sorts as."""
    if out_dir is None:
        return None
    best = None
    for path in out_dir.glob("security-monitor-*.json"):
        if path.name == exclude:
            continue
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            when, value = data.get("started_at"), data.get("score")
        except (OSError, ValueError, AttributeError):
            continue
        if isinstance(when, str) and when < started_at and isinstance(value, int) and (best is None or when > best[0]):
            best = (when, value)
    return best[1] if best else None


def report_name(day, trigger, deploy_id):
    suffix = f"-after-deploy-{deploy_id}" if trigger == "after_deploy" else ""
    return f"security-monitor-{day}{suffix}.json"


def alert_text(report, report_path=None, max_lines=12):
    day = _dt.date.fromisoformat(report["started_at"][:10])
    label = {"daily": "daily", "manual": "manual"}.get(report["trigger"], f"after deploy {report['deploy_id']}")
    shown = "n/a (nothing measured)" if report["score"] is None else str(report["score"])
    was = f" (was {report['previous_score']})" if report["previous_score"] is not None else ""
    head = [f"Earnalism security — {day.day} {day.strftime('%b %Y')} {label} — score {shown}{was}"]
    body = []
    if report["alerts"]:
        body.append("Needs you:")
        body += [f"{i}. [{a['severity']}] {a['text']}" for i, a in enumerate(report["alerts"], 1)]
    checks = report["checks"]
    unchecked = [c for c in checks if c["status"] not in MEASURED]
    if report["status"] == "incomplete":
        ran = len(checks) - len(unchecked)
        body.append(f"Incomplete: {ran} of {len(checks)} checks ran (coverage {round(report['coverage'] * 100)}%)")
    elif not report["alerts"]:
        body.append(f"No action needed — score {shown}")
    groups = {}
    for c in unchecked:
        groups.setdefault(f"{c['status']}: {c['summary']}", []).append(c)
    for reason, items in groups.items():
        urgent = [c["id"] for c in items if c["severity"] in URGENT]
        other = [c["id"] for c in items if c["severity"] not in URGENT]
        ids = "; ".join(([f"urgent {', '.join(urgent)}"] if urgent else []) + ([", ".join(other)] if other else []))
        body.append(f"Not checked ({reason}): {ids}")
    tail = [f"Report: {report_path}"] if report_path else []
    room = max_lines - len(head) - len(tail)
    if len(body) > room:
        keep = body[:room - 1]
        body = keep + [f"… {len(body) - len(keep)} more lines in the report"]
    return "\n".join(head + body + tail)


def parse(argv):
    p = argparse.ArgumentParser(prog="monitor.py", description="Earnalism security monitor (read-only).")
    p.add_argument("--trigger", choices=TRIGGERS)
    p.add_argument("--deploy-id")
    p.add_argument("--commit")
    p.add_argument("--only", help="comma-separated check ids")
    p.add_argument("--offline", action="store_true", help="no network; network checks are not_run")
    p.add_argument("--out", help="directory for the JSON report")
    p.add_argument("--list", action="store_true", help="print registered check ids and exit")
    return p.parse_args(argv)


def main(argv=None):
    args = parse(argv)
    if args.list:
        for check in REGISTRY:
            print(f"{check.id} {check.area} {check.severity}")
        return 0
    if not args.trigger:
        raise MonitorError("--trigger is required")
    if args.commit is not None and not re.fullmatch(r"[0-9a-f]{40}", args.commit):
        raise MonitorError("--commit must be a full 40-character lowercase SHA")
    if args.deploy_id is not None and not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", args.deploy_id):
        raise MonitorError("--deploy-id must match [A-Za-z0-9_-]{1,64}")
    if args.trigger == "after_deploy" and not (args.deploy_id and args.commit):
        raise MonitorError("--trigger after_deploy needs --deploy-id and --commit")
    selected = list(REGISTRY)
    if args.only:
        wanted = [item.strip() for item in args.only.split(",") if item.strip()]
        unknown = [item for item in wanted if item not in BY_ID]
        if unknown or not wanted:
            raise MonitorError(f"unknown check id: {', '.join(unknown) or '(none given)'}")
        selected = [check for check in REGISTRY if check.id in wanted]
    baseline = json.loads(BASELINE.read_text(encoding="utf-8"))
    started = _dt.datetime.now(_dt.timezone.utc)
    ctx = {"offline": args.offline, "baseline": baseline, "trigger": args.trigger,
           "deploy_id": args.deploy_id, "commit": args.commit}
    results = [run_check(check, ctx) for check in selected]
    finished = _dt.datetime.now(_dt.timezone.utc)
    out_dir = Path(args.out) if args.out else None
    name = report_name(started.date().isoformat(), args.trigger, args.deploy_id)
    report = {"schema_version": 1, "run_id": str(uuid.uuid4()), "trigger": args.trigger,
              "started_at": started.strftime("%Y-%m-%dT%H:%M:%SZ"),
              "finished_at": finished.strftime("%Y-%m-%dT%H:%M:%SZ"),
              "commit": args.commit or _git_head(), "live_commit": None, "deploy_id": args.deploy_id,
              "status": run_status(results), "coverage": coverage(results),
              "coverage_by_severity": coverage_by_severity(results),
              "score": score(results), "previous_score": None,
              "counts": counts(results), "checks": results, "alerts": alerts(results), "autofix": None}
    report["previous_score"] = _previous_score(out_dir, name, report["started_at"])
    if out_dir is None:
        print(json.dumps(report, indent=2, sort_keys=False))
    else:
        out_dir.mkdir(parents=True, exist_ok=True)
        path = out_dir / name
        path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
        print(alert_text(report, path.as_posix()))
    code = exit_code(results)
    if code == 2:
        print(f"monitor incomplete: {counts(results)['pass'] + counts(results)['fail']} of {len(results)} checks ran "
              f"(coverage {round(report['coverage'] * 100)}%); not a healthy result", file=sys.stderr)
    return code


if __name__ == "__main__":
    try:
        sys.exit(main())
    except MonitorError as exc:
        print(f"monitor error: {exc}", file=sys.stderr)
        sys.exit(2)
    except SystemExit:
        raise
    except Exception as exc:  # Any crash is a monitor error, never a clean run.
        print(f"monitor error: {type(exc).__name__}: {exc}", file=sys.stderr)
        sys.exit(2)
