"""Provider checks: Render, Neon, Cloudflare, payments and GitHub (Task E3).

Read-only. ``ProviderClient`` is the only way the monitor talks to a provider: it sends GET only, to a
host on ``ALLOWED`` and a path matching that host's fixed list; anything else raises ``ProviderRefused``
before a byte is sent (stop condition "provider write attempted"). GitHub goes through ``gh api --method
GET`` behind the same allowlist. Render environment values are never requested (spec C9): no env-vars
path is listed. Credentials come from environment variables only and never enter evidence.
Standard library only.
"""
import datetime as _dt
import json
import os
import re
import shutil
import ssl
import subprocess
import urllib.error
import urllib.parse
import urllib.request
from collections import namedtuple

TIMEOUT = 8
MAX_BYTES = 1 << 20
USER_AGENT = "earnalism-security-monitor/1 (read-only)"

_ID = r"[A-Za-z0-9_-][A-Za-z0-9_.-]*"  # no "." or ".." segment
_REPO = rf"/repos/{_ID}/{_ID}"
# Fixed path allowlist per host (re.fullmatch on the path; the query string is separate).
ALLOWED = {
    "api.render.com": (
        r"/v1/services",
        r"/v1/services/srv-[a-z0-9]+",
        r"/v1/services/srv-[a-z0-9]+/deploys",
    ),
    "console.neon.tech": (
        r"/api/v2/projects/[a-z0-9-]+",
        r"/api/v2/projects/[a-z0-9-]+/branches",
        r"/api/v2/projects/[a-z0-9-]+/endpoints",
        r"/api/v2/projects/[a-z0-9-]+/branches/br-[a-z0-9-]+/roles",
        r"/api/v2/projects/[a-z0-9-]+/branches/br-[a-z0-9-]+/databases",
    ),
    "api.cloudflare.com": (
        r"/client/v4/zones",
        r"/client/v4/zones/[0-9a-f]{32}/settings/(ssl|min_tls_version)",
        r"/client/v4/zones/[0-9a-f]{32}/rulesets/phases/"
        r"(http_request_late_transform|http_request_cache_settings)/entrypoint",
        r"/client/v4/graphql",
    ),
    "api.paddle.com": (r"/notification-settings",),
    "sandbox-api.paddle.com": (r"/notification-settings",),
    "theearnalism.com": (r"/api/v1/health/security",),
    "api.github.com": (
        rf"{_REPO}/actions/workflows/{_ID}\.ya?ml/runs",
        rf"{_REPO}/dependabot/alerts",
        rf"{_REPO}/code-scanning/alerts",
        rf"{_REPO}/secret-scanning/alerts",
        rf"{_REPO}/branches/{_ID}",
        rf"{_REPO}/branches/{_ID}/protection",
        rf"{_REPO}/rules/branches/{_ID}",
    ),
}
GH_HOST = "api.github.com"

Response = namedtuple("Response", "status body")


class ProviderRefused(Exception):
    """A request outside GET + allowlist. Raised before any network I/O; a monitor bug, exit 2."""


class ProviderUnavailable(Exception):
    """Host unreachable, tool absent or unauthenticated: the check is not_run, never pass."""


def validate(method, host, path):
    if method != "GET":
        raise ProviderRefused(f"{method} {host}{path}: provider calls are GET only")
    patterns = ALLOWED.get(host)
    if patterns is None:
        raise ProviderRefused(f"GET {host}{path}: host not on the provider allowlist")
    if not isinstance(path, str) or "?" in path or "#" in path or not any(
            re.fullmatch(p, path) for p in patterns):
        raise ProviderRefused(f"GET {host}{path}: path not on the allowlist for {host}")


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def http_transport(host, path, query, headers):
    url = f"https://{host}{path}" + (f"?{urllib.parse.urlencode(query)}" if query else "")
    cafile = os.environ.get("SSL_CERT_FILE") or os.environ.get("REQUESTS_CA_BUNDLE")
    context = ssl.create_default_context(cafile=cafile if cafile and os.path.isfile(cafile) else None)
    opener = urllib.request.build_opener(_NoRedirect, urllib.request.HTTPSHandler(context=context))
    req = urllib.request.Request(url, method="GET", headers={"User-Agent": USER_AGENT,
                                                             "Accept": "application/json", **headers})
    try:
        with opener.open(req, timeout=TIMEOUT) as resp:
            status, raw = resp.status, resp.read(MAX_BYTES + 1)
    except urllib.error.HTTPError as exc:
        status, raw = exc.code, exc.read(MAX_BYTES + 1)
    except (urllib.error.URLError, OSError) as exc:
        raise ProviderUnavailable(f"{host} unreachable ({type(exc).__name__})") from None
    if len(raw) > MAX_BYTES:
        raise ProviderUnavailable(f"{host}{path}: response above the 1 MiB cap")
    return Response(status, _json(raw))


def gh_transport(host, path, query, headers):
    if shutil.which("gh") is None:
        raise ProviderUnavailable("gh not installed")
    target = path.lstrip("/") + (f"?{urllib.parse.urlencode(query)}" if query else "")
    try:
        out = subprocess.run(["gh", "api", "--method", "GET", "-H", "Accept: application/vnd.github+json",
                              target], capture_output=True, timeout=30)
    except (OSError, subprocess.SubprocessError) as exc:
        raise ProviderUnavailable(f"gh api failed to run ({type(exc).__name__})") from None
    if len(out.stdout) > MAX_BYTES:
        raise ProviderUnavailable(f"{path}: response above the 1 MiB cap")
    if out.returncode == 0:
        return Response(200, _json(out.stdout))
    code = re.search(rb"\(HTTP (\d{3})\)", out.stderr or b"")
    if not code:
        raise ProviderUnavailable("gh api gave no HTTP status (not authenticated or offline)")
    return Response(int(code.group(1)), _json(out.stdout))


def _json(raw):
    try:
        return json.loads(raw.decode("utf-8")) if raw else None
    except (UnicodeDecodeError, ValueError):
        return None


class ProviderClient:
    """GET-only, path-allowlisted client; transports are injectable for tests."""

    def __init__(self, http=None, gh=None):
        self._http, self._gh = http or http_transport, gh or gh_transport
        self.calls = []

    def request(self, method, host, path, query=None, headers=None):
        validate(method, host, path)  # Raises before any transport is touched.
        self.calls.append(f"{method} {host}{path}")
        transport = self._gh if host == GH_HOST else self._http
        return transport(host, path, dict(query or {}), dict(headers or {}))

    def get(self, host, path, query=None, headers=None):
        return self.request("GET", host, path, query, headers)


# --- check plumbing -------------------------------------------------------------------------------

class _NotRun(Exception):
    def __init__(self, summary, reason, **extra):
        super().__init__(summary)
        self.summary, self.evidence = summary, {"reason": reason, **extra}


class _Error(Exception):
    def __init__(self, summary, **evidence):
        super().__init__(summary)
        self.summary, self.evidence = summary, {"reason": "provider_error", **evidence}


def _result(check, status, summary, evidence=None):
    return {"id": check.id, "area": check.area, "severity": check.severity, "status": status,
            "summary": summary, "evidence": evidence or {},
            "needs": {"host": ", ".join(check.hosts) or None,
                      "credential": ", ".join(check.credentials) or None}}


def _verdict(check, problems, ok_summary, evidence):
    if problems:
        return _result(check, "fail", "; ".join(problems), {**evidence, "problems": problems})
    return _result(check, "pass", ok_summary, evidence)


def _guarded(fn):
    def run(check, ctx):
        try:
            return fn(check, ctx)
        except ProviderUnavailable as exc:
            return _result(check, "not_run", str(exc), {"reason": "host_unreachable"})
        except _NotRun as exc:
            return _result(check, "not_run", exc.summary, exc.evidence)
        except _Error as exc:
            return _result(check, "error", exc.summary, exc.evidence)
    run.__name__ = fn.__name__
    return run


def _client(ctx):
    if ctx.get("client") is None:
        ctx["client"] = ProviderClient()
    return ctx["client"]


def _bearer(name):
    return {"Authorization": f"Bearer {os.environ[name]}"}


def _ok(resp, what):
    if resp.status != 200 or resp.body is None:
        raise _Error(f"{what} answered HTTP {resp.status}", http_status=resp.status)
    return resp.body


def _summary(ctx):
    """The app's probe-secret security summary (spec section 7), fetched once per run."""
    if "_summary" not in ctx:
        hosts = ctx["baseline"]["hosts"]
        resp = _client(ctx).get(hosts["site"], hosts["summary_path"],
                                headers={hosts["summary_probe_header"]: os.environ["MONITOR_PROBE_SECRET"]})
        body = resp.body if isinstance(resp.body, dict) else {}
        if resp.status == 403 and hosts["region_unavailable_code"] in json.dumps(body):
            raise _NotRun("probe region unavailable", "probe_region_unavailable")
        if resp.status in (401, 403):
            raise _Error(f"security summary refused the probe secret (HTTP {resp.status})", http_status=resp.status)
        ctx["_summary"] = _ok(resp, "security summary")
    return ctx["_summary"]


# --- Render ---------------------------------------------------------------------------------------

def _auto_deploy_on(service):
    trigger = service.get("autoDeployTrigger")
    if trigger is not None:
        return trigger != "off"
    return service.get("autoDeploy") != "no"


RENDER_PAGE, RENDER_MAX_PAGES = 100, 10


def _render_services(client, host, auth):
    """Every service in the workspace, following the cursor (bounded; more pages is an error, not a pass)."""
    listed, cursor = [], None
    for _ in range(RENDER_MAX_PAGES):
        query = {"limit": RENDER_PAGE, **({"cursor": cursor} if cursor else {})}
        page = _ok(client.get(host, "/v1/services", query, auth), "Render services")
        if not isinstance(page, list):
            raise _Error("Render services listing is not a list")
        listed += page
        if len(page) < RENDER_PAGE:
            return listed
        cursor = page[-1].get("cursor")
        if not cursor:
            raise _Error("Render services page is full but carries no cursor")
    raise _Error(f"Render services listing exceeds {RENDER_MAX_PAGES} pages of {RENDER_PAGE}")


def _expected_commit(ctx, base):
    if ctx.get("commit"):
        return ctx["commit"], "stated deploy commit"
    repo, branch = base["github"]["repo"], base["github"]["branch"]
    try:
        resp = _client(ctx).get(GH_HOST, f"/repos/{repo}/branches/{branch}")
        sha = (resp.body or {}).get("commit", {}).get("sha") if resp.status == 200 else None
        if sha:
            return sha, f"origin/{branch} (GitHub)"
    except ProviderUnavailable:
        pass
    try:
        out = subprocess.run(["git", "rev-parse", f"origin/{branch}"], capture_output=True, text=True, timeout=10)
        if out.returncode == 0 and re.fullmatch(r"[0-9a-f]{40}", out.stdout.strip()):
            return out.stdout.strip(), f"origin/{branch} (local ref)"
    except (OSError, subprocess.SubprocessError):
        pass
    return None, None


@_guarded
def render_deploy(check, ctx):
    base, client = ctx["baseline"], _client(ctx)
    expected = base["render"]
    sid, auth, host = expected["service_id"], _bearer("MONITOR_RENDER_API_KEY"), "api.render.com"
    service = _ok(client.get(host, f"/v1/services/{sid}", headers=auth), "Render service")
    deploys = _ok(client.get(host, f"/v1/services/{sid}/deploys", {"limit": 1}, auth), "Render deploys")
    listed = _render_services(client, host, auth)
    latest = (deploys[0].get("deploy", deploys[0]) if deploys else {})
    commit = (latest.get("commit") or {}).get("id")
    want, source = _expected_commit(ctx, base)
    services = [item.get("service", item) for item in listed]
    suspended = sorted(s.get("id", "?") for s in services if s.get("suspended") not in (None, "not_suspended"))
    if service.get("suspended") not in (None, "not_suspended") and sid not in suspended:
        suspended.append(sid)
    problems = []
    if not latest:
        problems.append("no deploy found")
    elif latest.get("status") != "live":
        problems.append(f"latest deploy {latest.get('id')} is {latest.get('status')}, not live")
    if want is None:
        raise _Error("expected commit unknown (no stated commit, origin/main unreadable)")
    if latest and commit != want:
        problems.append(f"live commit {str(commit)[:12]} differs from {source} {want[:12]}")
    if _auto_deploy_on(service) != expected["auto_deploy"]:
        problems.append("auto-deploy is on" if _auto_deploy_on(service) else "auto-deploy is off")
    if len(suspended) > expected["suspended_services_allowed"]:
        problems.append(f"suspended services: {', '.join(suspended)}")
    evidence = {"service_id": sid, "service_name": service.get("name"),
                "auto_deploy": _auto_deploy_on(service), "deploy_id": latest.get("id"),
                "deploy_status": latest.get("status"), "deploy_commit": commit,
                "expected_commit": want, "expected_from": source,
                "services_listed": len(services), "suspended": suspended, "env_values_requested": False}
    return _verdict(check, problems, f"deploy {latest.get('id')} live at {str(commit)[:12]}; auto-deploy off",
                    evidence)


# --- Neon -----------------------------------------------------------------------------------------

NEON = "console.neon.tech"


def _neon(ctx, path, what):
    return _ok(_client(ctx).get(NEON, path, headers=_bearer("MONITOR_NEON_API_KEY")), what)


def _neon_default_branch(ctx, pid):
    if "_neon_branches" not in ctx:
        ctx["_neon_branches"] = _neon(ctx, f"/api/v2/projects/{pid}/branches", "Neon branches").get("branches", [])
    branches = ctx["_neon_branches"]
    default = next((b for b in branches if b.get("default")), None)
    if default is None:
        raise _Error("Neon project has no default branch")
    return default, branches


# The summary's runtime_role object carries operations/runtime_role.py OWNER_FLAGS (E2); any true one is owner-level.
RUNTIME_ROLE_FLAGS = ("superuser", "create_role", "create_database", "neon_superuser_member", "privileged_role_member",
                      "database_owner", "database_create", "schema_create", "owns_schema", "owns_public_objects",
                      "has_temp")


@_guarded
def neon_roles(check, ctx):
    rules = ctx["baseline"]["neon_roles"]
    pid = rules["project_id"]
    default, _ = _neon_default_branch(ctx, pid)
    bid = default["id"]
    roles = [r.get("name") for r in _neon(ctx, f"/api/v2/projects/{pid}/branches/{bid}/roles",
                                          "Neon roles").get("roles", [])]
    dbs = _neon(ctx, f"/api/v2/projects/{pid}/branches/{bid}/databases", "Neon databases").get("databases", [])
    summary = _summary(ctx)
    owners = {d.get("name"): d.get("owner_name") for d in dbs}
    runtime, backup = rules["runtime"], rules["backup_read_only"]
    problems = []
    extra = sorted(set(roles) - set(rules["allowed"]))
    if extra:
        problems.append(f"unexpected roles: {', '.join(extra)}")
    if runtime not in roles:
        problems.append(f"runtime role {runtime} is missing")
    owned = sorted(db for db, owner in owners.items() if owner == runtime)
    if owned:
        problems.append(f"runtime role {runtime} owns database {', '.join(owned)}")
    if summary.get("runtime_role_is_owner") is not False:
        problems.append(f"app reports runtime_role_is_owner={summary.get('runtime_role_is_owner')!r}")
    # S30: superuser, create-role, create-database or neon_superuser membership is owner-equivalent.
    attrs = summary.get("runtime_role") if isinstance(summary.get("runtime_role"), dict) else {}
    for key in RUNTIME_ROLE_FLAGS:
        if attrs.get(key):
            problems.append(f"runtime role has {key}")
    if any(owner == backup for owner in owners.values()):
        problems.append(f"backup role {backup} owns a database")
    if summary.get("backup_role_read_only") is False:
        problems.append(f"app reports backup role {backup} is not read-only")
    evidence = {"project_id": pid, "branch_id": bid, "roles": sorted(r for r in roles if r),
                "database_owners": owners, "runtime_role_is_owner": summary.get("runtime_role_is_owner"),
                "runtime_role_attributes": {k: attrs.get(k) for k in RUNTIME_ROLE_FLAGS if k in attrs},
                "backup_role_read_only": summary.get("backup_role_read_only", "not_reported")}
    return _verdict(check, problems, "roles as baseline; runtime role not owner", evidence)


@_guarded
def neon_endpoints(check, ctx):
    rules = ctx["baseline"]["neon_roles"]
    pid = rules["project_id"]
    project = _neon(ctx, f"/api/v2/projects/{pid}", "Neon project").get("project", {})
    default, branches = _neon_default_branch(ctx, pid)
    endpoints = _neon(ctx, f"/api/v2/projects/{pid}/endpoints", "Neon endpoints").get("endpoints", [])
    problems = []
    names = {b.get("id"): b.get("name") for b in branches}
    elsewhere = sorted({e.get("branch_id") for e in endpoints if e.get("branch_id") != default["id"]})
    if elsewhere:
        problems.append("branches with compute besides the default: "
                        + ", ".join(f"{names.get(b, '?')} ({b})" for b in elsewhere))
    primary = [e for e in endpoints if e.get("branch_id") == default["id"] and e.get("type") == "read_write"]
    replicas = [e.get("id") for e in endpoints if e.get("branch_id") == default["id"] and e.get("type") != "read_write"]
    if len(primary) != 1:
        problems.append(f"default branch has {len(primary)} read-write endpoints, expected 1")
    if replicas:
        problems.append(f"unexpected endpoints: {', '.join(replicas)}")
    pooled = all(e.get("pooler_enabled") is True or e.get("pooler_mode") == "transaction" for e in primary)
    if rules["pooler_required"] and primary and not pooled:
        problems.append("connection pooler is off on the primary endpoint")
    settings = project.get("settings") or {}
    if rules["plan"] == "launch":
        plan_limited = {name: "not_available_on_plan" for name in rules["not_available_on_plan"]}
    else:
        allowed = (settings.get("allowed_ips") or {}).get("ips") or []
        plan_limited = {"ip_allow": f"{len(allowed)} entries",
                        "protected_branches": sum(1 for b in branches if b.get("protected"))}
    evidence = {"project_id": pid, "default_branch": default["id"],
                "endpoints": [{"id": e.get("id"), "branch_id": e.get("branch_id"), "type": e.get("type"),
                               "pooler_enabled": e.get("pooler_enabled"), "pooler_mode": e.get("pooler_mode")}
                              for e in endpoints],
                "plan": rules["plan"], **plan_limited}
    return _verdict(check, problems, "one pooled primary endpoint on the default branch", evidence)


# --- Cloudflare -----------------------------------------------------------------------------------

CF = "api.cloudflare.com"
R2_CLASS_B = ("HeadBucket", "HeadObject", "GetObject", "UsageSummary", "GetBucketEncryption",
              "GetBucketLocation", "GetBucketCors", "GetBucketLifecycleConfiguration")


def _cf(ctx, path, what, query=None, missing_ok=False):
    resp = _client(ctx).get(CF, path, query, _bearer("MONITOR_CLOUDFLARE_TOKEN"))
    if missing_ok and resp.status == 404:
        return None
    body = _ok(resp, what)
    if not isinstance(body, dict) or body.get("success") is not True:
        raise _Error(f"{what}: Cloudflare reported failure",
                     codes=[e.get("code") for e in body.get("errors") or []])
    return body.get("result")


def _cf_zone(ctx):
    if "_cf_zone" not in ctx:
        site = ctx["baseline"]["hosts"]["site"]
        zones = _cf(ctx, "/client/v4/zones", "Cloudflare zones", {"name": site}) or []
        zone = next((z for z in zones if z.get("name") == site), None)
        if zone is None:
            raise _Error(f"zone {site} not visible to the token")
        ctx["_cf_zone"] = zone
    return ctx["_cf_zone"]


@_guarded
def cf_zone(check, ctx):
    expected = ctx["baseline"]["cloudflare"]
    zone = _cf_zone(ctx)
    zid = zone["id"]
    ssl_mode = (_cf(ctx, f"/client/v4/zones/{zid}/settings/ssl", "SSL setting") or {}).get("value")
    min_tls = (_cf(ctx, f"/client/v4/zones/{zid}/settings/min_tls_version", "minimum TLS") or {}).get("value")
    transform = _cf(ctx, f"/client/v4/zones/{zid}/rulesets/phases/http_request_late_transform/entrypoint",
                    "request header transform rules", missing_ok=True) or {}
    cache = _cf(ctx, f"/client/v4/zones/{zid}/rulesets/phases/http_request_cache_settings/entrypoint",
                "cache rules", missing_ok=True) or {}
    header = expected["origin_header_name"].lower()
    # Only header names and operations are kept; the response's header value is discarded unread.
    origin_rules = [r.get("id") for r in transform.get("rules") or [] if r.get("enabled", True) and any(
        name.lower() == header and (spec or {}).get("operation") == "set"
        for name, spec in ((r.get("action_parameters") or {}).get("headers") or {}).items())]
    cache_rules = [{"description": r.get("description"), "enabled": r.get("enabled", True),
                    "cache": (r.get("action_parameters") or {}).get("cache")} for r in cache.get("rules") or []]
    problems = []
    if ssl_mode != expected["ssl_mode"]:
        problems.append(f"SSL mode is {ssl_mode}, expected {expected['ssl_mode']} (Full strict)")
    if min_tls != expected["min_tls_version"]:
        problems.append(f"minimum TLS is {min_tls}, expected {expected['min_tls_version']}")
    if expected["origin_header_transform_rule_present"] and not origin_rules:
        problems.append(f"no enabled transform rule sets {header}")
    if isinstance(expected["cache_rules"], list):
        if cache_rules != expected["cache_rules"]:
            problems.append("cache rules differ from the baseline")
        cache_state = "compared"
    else:
        cache_state = "unrecorded"
    evidence = {"zone_id": zid, "ssl_mode": ssl_mode, "min_tls_version": min_tls,
                "origin_header_rule_ids": origin_rules, "origin_header_value_read": False,
                "cache_rules": cache_rules, "cache_rules_baseline": cache_state}
    note = "" if cache_state == "compared" else "; cache rules unrecorded in the baseline (reported only)"
    return _verdict(check, problems, f"SSL {ssl_mode}, TLS {min_tls}, origin header rule present{note}", evidence)


R2_QUERY = (
    "query($accountTag:string!,$start:Time!,$end:Time!,$actions:[string!]){viewer{accounts(filter:"
    "{accountTag:$accountTag}){r2OperationsAdaptiveGroups(limit:10000,filter:{datetime_geq:$start,"
    "datetime_leq:$end,actionType_in:$actions}){sum{requests}dimensions{actionType}}}}}")


@_guarded
def cost_r2_ops(check, ctx):
    limits = ctx["baseline"]["thresholds"]
    zone = _cf_zone(ctx)
    account = (zone.get("account") or {}).get("id")
    if not account:
        raise _Error("zone carries no account id")
    now = ctx.get("now") or _dt.datetime.now(_dt.timezone.utc)
    start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    variables = {"accountTag": account, "start": start.strftime("%Y-%m-%dT%H:%M:%SZ"),
                 "end": now.strftime("%Y-%m-%dT%H:%M:%SZ"), "actions": list(R2_CLASS_B)}
    # GraphQL over GET: the Analytics API has no mutations, and the client sends GET only.
    resp = _client(ctx).get(CF, "/client/v4/graphql", {"query": R2_QUERY, "variables": json.dumps(variables)},
                            _bearer("MONITOR_CLOUDFLARE_TOKEN"))
    body = _ok(resp, "Cloudflare analytics")
    if body.get("errors"):
        raise _Error("Cloudflare analytics returned errors", count=len(body["errors"]))
    # Fail closed: a null data block, no matching account or no operations field is an error, never 0 usage.
    data = body.get("data")
    viewer = data.get("viewer") if isinstance(data, dict) else None
    accounts = viewer.get("accounts") if isinstance(viewer, dict) else None
    if not isinstance(accounts, list) or not accounts or not isinstance(accounts[0], dict):
        raise _Error("Cloudflare analytics returned no account data for the zone's account")
    groups = accounts[0].get("r2OperationsAdaptiveGroups")
    if not isinstance(groups, list):
        raise _Error("Cloudflare analytics returned no r2OperationsAdaptiveGroups")
    used = sum(int((g.get("sum") or {}).get("requests") or 0) for g in groups)
    free, warn = limits["r2_class_b_free_monthly"], limits["r2_class_b_warn_fraction"]
    fraction = round(used / free, 4)
    evidence = {"period_start": variables["start"], "period_end": variables["end"], "class_b_requests": used,
                "free_monthly": free, "fraction": fraction, "warn_fraction": warn}
    if fraction >= 1:
        return _result(check, "fail", f"R2 Class B at {fraction:.0%} of the free allowance: metered cost "
                       "has started; no spending without the owner's word", {**evidence, "level": "over"})
    if fraction >= warn:
        return _result(check, "fail", f"warning: R2 Class B at {fraction:.0%} of the free allowance (warn at "
                       f"{warn:.0%}); no spending without the owner's word", {**evidence, "level": "warn"})
    return _result(check, "pass", f"R2 Class B at {fraction:.0%} of the free allowance", {**evidence, "level": "ok"})


# --- Payments -------------------------------------------------------------------------------------

@_guarded
def pay_razorpay(check, ctx):
    expected = ctx["baseline"]["payments"]["razorpay"]
    razorpay = _summary(ctx).get("razorpay") or {}
    # E2: the summary reports the key id's prefix class (test|live|unset|other), never the key.
    mode, klass = razorpay.get("mode"), razorpay.get("key_prefix_class")
    problems = []
    if mode != expected["mode"]:
        problems.append(f"Razorpay mode is {mode}, expected {expected['mode']}")
    want = expected["key_prefix_while_not_live_approved"]  # "rzp_test_"
    if klass is None:
        problems.append("app summary does not report razorpay.key_prefix_class")
    elif expected["mode"] == "test" and klass in ("live", "other"):
        problems.append(f"Razorpay key prefix class is {klass}, expected {want} (or unset) while not live-approved")
    elif razorpay.get("enabled") and klass == "unset":
        problems.append("Razorpay is enabled without a key id")
    evidence = {"enabled": razorpay.get("enabled"), "mode": mode, "key_prefix_class": klass}
    return _verdict(check, problems, f"Razorpay in {mode} mode", evidence)


@_guarded
def pay_paddle(check, ctx):
    """Root ruling (E3 fix 1): while the baseline says Paddle is off, measure "disabled as expected" from
    the app summary; only a baseline that turns Paddle on brings in the Paddle API key and its checks."""
    expected = ctx["baseline"]["payments"]["paddle"]
    want = ctx["baseline"]["summary_expected"]["paddle"]
    env = expected["environment"]
    app = _summary(ctx).get("paddle")
    if not isinstance(app, dict) or not isinstance(app.get("enabled"), bool):
        return _result(check, "fail", "app summary does not report paddle.enabled", {"summary_paddle": app})
    state = {"summary_enabled": app["enabled"], "summary_environment": app.get("environment"),
             "baseline_enabled": want["enabled"], "expected_environment": env}
    problems = []
    if app.get("environment") != env:
        problems.append(f"app Paddle environment is {app.get('environment')}, expected {env}")
    if not want["enabled"]:
        if app["enabled"]:
            problems.insert(0, "Paddle is enabled in the app while the baseline says it is off")
        return _verdict(check, problems, "Paddle disabled as expected", state)
    if not app["enabled"]:
        problems.insert(0, "Paddle is disabled in the app while the baseline says it is on")
    if not os.environ.get("MONITOR_PADDLE_API_KEY"):
        if problems:
            return _result(check, "fail", "; ".join(problems), {**state, "problems": problems})
        return _result(check, "not_run", "credential missing: MONITOR_PADDLE_API_KEY for api.paddle.com, "
                       "sandbox-api.paddle.com", {**state, "reason": "credential_missing",
                                                  "missing": ["MONITOR_PADDLE_API_KEY"]})
    key = os.environ["MONITOR_PADDLE_API_KEY"]
    key_env = "live" if key.startswith("pdl_live_") else "sandbox" if key.startswith("pdl_sdbx_") else None
    if key_env is not None and key_env != env:
        return _result(check, "fail", f"Paddle key is for {key_env}, baseline expects {env}",
                       {"key_environment": key_env, "expected_environment": env})
    host = "sandbox-api.paddle.com" if env == "sandbox" else "api.paddle.com"
    resp = _client(ctx).get(host, "/notification-settings", headers={"Authorization": f"Bearer {key}"})
    if resp.status in (401, 403):
        raise _Error(f"Paddle {env} refused the key (HTTP {resp.status}): wrong environment or scope",
                     http_status=resp.status)
    rows = _ok(resp, "Paddle notification settings").get("data") or []
    # Whitelist fields: the endpoint secret key in each row is never kept.
    settings = [{"id": r.get("id"), "type": r.get("type"), "destination": r.get("destination"),
                 "active": r.get("active"),
                 "events": sorted(e.get("name") for e in r.get("subscribed_events") or [])} for r in rows]
    url, wanted = expected["notification_url"], sorted(expected["expected_events"])
    ours = [s for s in settings if s["destination"] == url and s["active"] is expected["notification_active"]]
    others = [s["destination"] for s in settings if s["active"] and s["destination"] != url]
    if len(ours) != 1:
        problems.append(f"{len(ours)} active notification destinations at {url}, expected 1")
    if others:
        problems.append(f"other active notification destinations: {', '.join(map(str, others))}")
    for s in ours:
        extra, missing = sorted(set(s["events"]) - set(wanted)), sorted(set(wanted) - set(s["events"]))
        if extra:
            problems.append(f"unexpected events: {', '.join(extra)}")
        if missing:
            problems.append(f"missing events: {', '.join(missing)}")
    evidence = {**state, "environment": env, "key_environment": key_env or "unprefixed",
                "notification_settings": settings}
    return _verdict(check, problems, f"Paddle {env}: one active destination with the expected events", evidence)


# --- GitHub ---------------------------------------------------------------------------------------

def _gh(ctx, path, query=None):
    return _client(ctx).get(GH_HOST, path, query)


def _message(resp):
    return str((resp.body or {}).get("message", "")) if isinstance(resp.body, dict) else ""


@_guarded
def gh_ci(check, ctx):
    gh = ctx["baseline"]["github"]
    resp = _gh(ctx, f"/repos/{gh['repo']}/actions/workflows/{gh['ci_workflow_file']}/runs",
               {"branch": gh["branch"], "status": "completed", "per_page": 1})
    runs = _ok(resp, "workflow runs").get("workflow_runs") or []
    if not runs:
        return _result(check, "fail", f"no completed {gh['branch']} run of {gh['ci_workflow_name']}", {"runs": 0})
    run = runs[0]
    evidence = {"run_number": run.get("run_number"), "name": run.get("name"), "conclusion": run.get("conclusion"),
                "head_sha": run.get("head_sha"), "created_at": run.get("created_at")}
    problems = []
    if run.get("name") != gh["ci_workflow_name"]:
        problems.append(f"workflow is named {run.get('name')!r}, expected {gh['ci_workflow_name']!r}")
    if run.get("conclusion") != "success":
        problems.append(f"last {gh['branch']} CI run #{run.get('run_number')} concluded {run.get('conclusion')}")
    return _verdict(check, problems, f"last {gh['branch']} CI run #{run.get('run_number')} succeeded", evidence)


def _scanning(ctx, path, kind):
    resp = _gh(ctx, path, {"state": "open", "per_page": 100})
    if resp.status in (403, 404):
        return "not_enabled", []
    return "enabled", _ok(resp, kind)


@_guarded
def gh_alerts(check, ctx):
    repo = ctx["baseline"]["github"]["repo"]
    urgent = ("high", "critical")
    resp = _gh(ctx, f"/repos/{repo}/dependabot/alerts", {"state": "open", "severity": "high,critical",
                                                          "per_page": 100})
    problems = []
    if resp.status in (403, 404) and "disabled" in _message(resp).lower():
        problems.append("Dependabot alerts are disabled")
        dependabot = []
    elif resp.status in (403, 404):
        raise _NotRun(f"no read access to Dependabot alerts (HTTP {resp.status})", "no_access")
    else:
        dependabot = [{"number": a.get("number"),
                       "package": ((a.get("dependency") or {}).get("package") or {}).get("name"),
                       "severity": (a.get("security_advisory") or {}).get("severity"),
                       "ghsa_id": (a.get("security_advisory") or {}).get("ghsa_id")}
                      for a in _ok(resp, "Dependabot alerts") if a.get("state", "open") == "open"]
        dependabot = [a for a in dependabot if a["severity"] in urgent]
        if dependabot:
            problems.append(f"{len(dependabot)} open high/critical Dependabot alerts: "
                            + ", ".join(f"{a['package']} {a['ghsa_id']}" for a in dependabot))
    code_state, code = _scanning(ctx, f"/repos/{repo}/code-scanning/alerts", "code scanning alerts")
    code = [{"number": a.get("number"), "rule": (a.get("rule") or {}).get("id"),
             "severity": (a.get("rule") or {}).get("security_severity_level")} for a in code]
    code = [a for a in code if a["severity"] in urgent]
    if code:
        problems.append(f"{len(code)} open high/critical code scanning alerts")
    secret_state, secret = _scanning(ctx, f"/repos/{repo}/secret-scanning/alerts", "secret scanning alerts")
    # Never keep the alert's secret field: number and type only.
    secret = [{"number": a.get("number"), "secret_type": a.get("secret_type")} for a in secret]
    if secret:
        problems.append(f"{len(secret)} open secret scanning alerts")
    evidence = {"dependabot_high_critical": dependabot, "code_scanning": code_state, "code_scanning_alerts": code,
                "secret_scanning": secret_state, "secret_scanning_alerts": secret}
    return _verdict(check, problems, "no open high or critical alerts", evidence)


@_guarded
def gh_branch(check, ctx):
    gh = ctx["baseline"]["github"]
    repo, branch, required = gh["repo"], gh["branch"], gh["required_check"]
    contexts, sources = set(), []
    resp = _gh(ctx, f"/repos/{repo}/branches/{branch}/protection")
    if resp.status == 200:
        checks = (resp.body or {}).get("required_status_checks") or {}
        contexts |= set(checks.get("contexts") or []) | {c.get("context") for c in checks.get("checks") or []}
        sources.append("branch_protection")
    elif resp.status not in (403, 404):
        _ok(resp, "branch protection")
    rules = _gh(ctx, f"/repos/{repo}/rules/branches/{branch}")
    if rules.status == 200 and isinstance(rules.body, list):
        for rule in rules.body:
            if rule.get("type") == "required_status_checks":
                sources.append("ruleset")
                contexts |= {c.get("context") for c in (rule.get("parameters") or {}).get(
                    "required_status_checks") or []}
    evidence = {"sources": sources, "required_contexts": sorted(c for c in contexts if c),
                "protection_http_status": resp.status}
    if required not in contexts:
        return _result(check, "fail", f"{branch} does not require the {required} check", evidence)
    return _result(check, "pass", f"{branch} requires {required}", evidence)


RUNNERS = {
    "render.deploy": render_deploy,
    "neon.roles": neon_roles,
    "neon.endpoints": neon_endpoints,
    "cf.zone": cf_zone,
    "cost.r2_ops": cost_r2_ops,
    "pay.razorpay": pay_razorpay,
    "pay.paddle": pay_paddle,
    "gh.ci": gh_ci,
    "gh.alerts": gh_alerts,
    "gh.branch": gh_branch,
}
