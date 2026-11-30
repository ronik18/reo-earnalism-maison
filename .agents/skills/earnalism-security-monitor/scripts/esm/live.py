"""Live-site, app-summary and service-worker checks (Task E2).

Live checks go through ``esm.http.LiveClient`` only (GET/HEAD, allowlisted hosts, redirects off; the one
POST is the reserved sign-in probe). The summary goes through ``esm.providers`` (its GET allowlist and
the probe-secret header). Before any live check runs, the site's home page is read once: a 403
``service_region_unavailable`` makes every live check ``not_run`` with reason ``probe_region_unavailable``
(stop condition). Evidence never holds a cookie value, token, presigned query or email.
Standard library only.
"""
import json
import os
import re
import time
import uuid
import xml.etree.ElementTree as ET
from pathlib import Path

from . import http as live_http
from .providers import ProviderUnavailable, _Error, _guarded, _NotRun, _result, _summary, _verdict

SKILL = Path(__file__).resolve().parents[2]
REPO_ROOT = next((p for p in SKILL.parents if (p / "AGENTS.md").is_file()), SKILL.parents[1])
HOME_PATH = "/en/"
SIGNIN_PAGE = "/en/sign-in/"
# The HTML region page carries no problem code; its body class is the stable marker (templates/web/region_unavailable.html).
REGION_HTML_MARKER = "launch-unavailable"
PROTECTED_OK = (401, 403, 404)
GRANT_OK = (401, 403, 404, 405)  # grant routes are POST-only; a GET probe may also answer 405
PUBLIC_READ_LIMIT = 120  # contracts/openapi.yaml x-rate-policies.public_read
PROBE_TOKEN = "monitor-probe-invalid-token"
SITEMAP_ALLOWED = re.compile(r"/(en|bn)/(titles/[^/?#]+/|explore/|learn/)?")


def _client(ctx):
    if ctx.get("live") is None:
        ctx["live"] = live_http.LiveClient()
    return ctx["live"]


def _site(ctx):
    return ctx["baseline"]["hosts"]["site"]


def _home(ctx):
    """The home page, read once per run; region refusal stops every live check."""
    if "_home" not in ctx:
        try:
            ctx["_home"] = _client(ctx).get(_site(ctx), HOME_PATH, {"Accept": "text/html"})
        except ProviderUnavailable as exc:
            ctx["_home"] = exc
    home = ctx["_home"]
    if isinstance(home, ProviderUnavailable):
        raise home
    code = ctx["baseline"]["hosts"]["region_unavailable_code"]
    text = home.body.decode("utf-8", "replace") if home.body else ""
    if home.status == 403 and (code in text or REGION_HTML_MARKER in text):
        raise _NotRun("probe region unavailable: the home page answers 403 service_region_unavailable",
                      "probe_region_unavailable")
    return home


def _home_ok(ctx):
    home = _home(ctx)
    if home.status != 200:
        raise _Error(f"home page answered HTTP {home.status}", http_status=home.status)
    return home


def live_check(fn):
    """Region gate first, then the check, inside the shared not_run/error handling."""
    def run(check, ctx):
        _home(ctx)
        return fn(check, ctx)
    run.__name__ = fn.__name__
    return _guarded(run)


def _flags(ctx):
    """Provider flags for CSP and Permissions-Policy: the app summary when readable, else the baseline."""
    expected = ctx["baseline"]["summary_expected"]
    # The baseline pins the payment providers but not video: without the summary, video is unknown (None).
    fallback = {"razorpay": expected["razorpay"], "paddle": expected["paddle"], "features": {"video": None}}
    if not os.environ.get("MONITOR_PROBE_SECRET"):
        return fallback, "baseline"
    try:
        return _summary(ctx), "summary"
    except (_NotRun, _Error, ProviderUnavailable):
        return fallback, "baseline"


def _enabled(flags, name):
    razor, paddle, feats = flags.get("razorpay") or {}, flags.get("paddle") or {}, flags.get("features") or {}
    return {"razorpay": bool(razor.get("enabled")),
            "paddle_sandbox": bool(paddle.get("enabled")) and paddle.get("environment") == "sandbox",
            "paddle_live": bool(paddle.get("enabled")) and paddle.get("environment") == "live",
            "video": None if feats.get("video") is None else bool(feats.get("video"))}[name]


# --- catalog discovery (public, anonymous) ---------------------------------------------------------

def _sitemap(ctx):
    if "_sitemap" not in ctx:
        ctx["_sitemap"] = _client(ctx).get(_site(ctx), "/sitemap.xml")
    return ctx["_sitemap"]


def _cover_path(site, cover):
    url = cover.get("url") if isinstance(cover, dict) else None
    if not isinstance(url, str):
        return None
    m = re.fullmatch(rf"(?:https://{re.escape(site)})?(/api/v1/content/covers/[0-9A-Za-z/._-]+)", url)
    return m.group(1) if m else None


def _catalog(ctx):
    """One public edition: ids, revision, units and cover URL. Missing pieces stay None."""
    if "_catalog" in ctx:
        return ctx["_catalog"]
    client, site, found = _client(ctx), _site(ctx), {"edition_id": None, "revision_id": None,
                                                     "units": [], "cover_path": None}
    listing = live_http.json_body(client.get(site, "/api/v1/catalog/collections")) or {}
    for coll in (listing.get("items") or [])[:5]:
        cid = coll.get("collection_id") if isinstance(coll, dict) else None
        if not isinstance(cid, str) or not re.fullmatch(r"[0-9a-f-]{36}", cid):
            continue
        detail = live_http.json_body(client.get(site, f"/api/v1/catalog/collections/{cid}")) or {}
        cards = [c for c in detail.get("items") or [] if isinstance(c, dict)]
        if cards:
            card = cards[0]
            found["edition_id"] = card.get("edition_id")
            found["cover_path"] = _cover_path(site, card.get("cover"))
            break
    eid = found["edition_id"]
    if not (isinstance(eid, str) and re.fullmatch(r"[0-9a-f-]{36}", eid)):
        # No published collection: take the first title the sitemap lists.
        sitemap = _sitemap(ctx)
        m = re.search(rf"<loc>https://{re.escape(site)}/[a-z]{{2}}/titles/([0-9a-f-]{{36}})/</loc>",
                      sitemap.body.decode("utf-8", "replace")) if sitemap.status == 200 else None
        eid = found["edition_id"] = m.group(1) if m else None
    if isinstance(eid, str) and re.fullmatch(r"[0-9a-f-]{36}", eid):
        edition = live_http.json_body(client.get(site, f"/api/v1/catalog/editions/{eid}")) or {}
        if found["cover_path"] is None:
            found["cover_path"] = _cover_path(site, edition.get("cover"))
        rev = edition.get("edition_revision_id")
        found["revision_id"] = rev if isinstance(rev, str) and re.fullmatch(r"[0-9a-f-]{36}", rev) else None
        units = live_http.json_body(client.get(site, f"/api/v1/catalog/editions/{eid}/units")) or {}
        found["units"] = [u["unit_id"] for u in units.get("items") or []
                          if isinstance(u, dict) and isinstance(u.get("unit_id"), str)
                          and re.fullmatch(r"[0-9a-f-]{36}", u["unit_id"])]
    else:
        found["edition_id"] = None
    ctx["_catalog"] = found
    return found


# --- tls.cert --------------------------------------------------------------------------------------

@live_check
def tls_cert(check, ctx):
    hosts, th = ctx["baseline"]["hosts"], ctx["baseline"]["thresholds"]
    client, problems, evidence = _client(ctx), [], {}
    order = ("TLSv1", "TLSv1.1", "TLSv1.2", "TLSv1.3")
    for host in (hosts["site"], hosts["assets"]):
        if client.is_proxied(host):
            # A re-terminating egress proxy presents its own certificate: the origin's is not observable.
            raise _NotRun(f"TLS to {host} passes through an HTTPS proxy; the site's certificate is not observable",
                          "tls_intercepting_proxy")
        info = client.tls(host)
        if not info.get("verified"):
            problems.append(f"{host}: certificate chain did not verify ({info.get('error')})")
            evidence[host] = {"verified": False}
            continue
        days = (info["not_after"] - time.time()) / 86400
        version = info.get("version")
        evidence[host] = {"verified": True, "days_left": round(days, 1), "version": version,
                          "issuer": info.get("issuer")}
        if days < th["tls_min_days_left"]:
            problems.append(f"{host}: certificate expires in {days:.1f} days (minimum {th['tls_min_days_left']})")
        if version not in order or order.index(version) < order.index(th["tls_min_version"]):
            problems.append(f"{host}: negotiated {version}, minimum {th['tls_min_version']}")
    return _verdict(check, problems, "certificates valid with enough days left; TLS 1.2 or newer", evidence)


# --- headers.core ----------------------------------------------------------------------------------

def _policy_map(value):
    out = {}
    for part in (value or "").split(","):
        name, _, val = part.strip().partition("=")
        if name:
            out[name.strip().lower()] = re.sub(r"\s+", " ", val.strip())
    return out


@live_check
def headers_core(check, ctx):
    base, h = ctx["baseline"], ctx["baseline"]["headers"]
    home, client, site = _home_ok(ctx), _client(ctx), _site(ctx)
    get = live_http.header
    problems, evidence = [], {}
    hsts = get(home, "strict-transport-security") or ""
    m = re.search(r"max-age=(\d+)", hsts)
    evidence["hsts_max_age"] = int(m.group(1)) if m else None
    if not m or int(m.group(1)) < h["hsts_min_seconds"]:
        problems.append(f"HSTS max-age below {h['hsts_min_seconds']} or missing")
    for name, want in (("x-content-type-options", h["x_content_type_options"]),
                       ("referrer-policy", h["referrer_policy"]), ("x-frame-options", h["x_frame_options"])):
        got = get(home, name)
        evidence[name] = got
        if (got or "").strip().lower() != want.lower():
            problems.append(f"{name} is {got!r}, expected {want!r}")
    pp = get(home, "permissions-policy")
    evidence["permissions-policy"] = pp
    if pp is None:
        problems.append("Permissions-Policy missing")
    else:
        want, got = _policy_map(h["permissions_policy"]), _policy_map(pp)
        flags, _ = _flags(ctx)
        paying = any(_enabled(flags, n) for n in ("razorpay", "paddle_sandbox", "paddle_live"))
        for name, value in want.items():
            have = got.get(name)
            if name == "payment" and have is not None and h.get("permissions_policy_payment_hosts_when_enabled") \
                    and paying and re.fullmatch(r"\(self( \"https://[a-z0-9.-]+\")*\)", have):
                continue
            if have != value:
                problems.append(f"Permissions-Policy {name}={have!r}, expected {value!r}")
    # A private response: the anonymous manifest refusal.
    rev = _catalog(ctx)["revision_id"] or str(uuid.UUID(int=0))
    private = client.get(site, f"/api/v1/content/manifests/{rev}", {"Accept": "application/json"})
    corp, cache = get(private, "cross-origin-resource-policy"), (get(private, "cache-control") or "").lower()
    evidence["private_response"] = {"status": private.status, "corp": corp, "cache_control": cache}
    if corp != h["cross_origin_resource_policy_private"]:
        problems.append(f"private response CORP is {corp!r}, expected {h['cross_origin_resource_policy_private']!r}")
    missing = [d for d in h["private_cache_control_contains"] if d not in cache]
    if missing:
        problems.append(f"private response Cache-Control lacks {', '.join(missing)}")
    cover = _catalog(ctx)["cover_path"]
    if cover:
        pub = client.get(site, cover)
        corp = get(pub, "cross-origin-resource-policy")
        evidence["public_cover"] = {"status": pub.status, "corp": corp}
        if pub.status == 200 and corp != h["cross_origin_resource_policy_public_covers"]:
            problems.append(f"public cover CORP is {corp!r}, expected {h['cross_origin_resource_policy_public_covers']!r}")
    else:
        evidence["public_cover"] = "unmeasured: no public cover discovered"
    return _verdict(check, problems, "core security headers as baseline", evidence)


# --- headers.csp -----------------------------------------------------------------------------------

def parse_csp(value):
    out = {}
    for part in (value or "").split(";"):
        tokens = part.split()
        if tokens:
            out.setdefault(tokens[0].lower(), tokens[1:])
    return out


def expected_csp(baseline, flags, observed):
    """Baseline directives plus enabled providers' hosts; placeholders resolved against ``observed``."""
    csp, hosts = baseline["csp"], baseline["hosts"]
    want = {k: list(v) for k, v in csp["directives"].items()}
    stream_pattern = re.compile(csp["when_enabled"]["video"]["stream_host_pattern"])
    seen = {s for sources in observed.values() for s in sources}
    for name, rule in csp["when_enabled"].items():
        on = _enabled(flags, name)
        if on is None:
            # Flag unknown (no summary): expect the whole block when any of its hosts is present, else none of
            # it, so a partial or altered block still fails.
            hosts_of = {s for d, v in rule.items() if isinstance(v, list) for s in v}
            on = any(s in seen or ("customer-<id>" in s and s.startswith("https://") and any(
                o.startswith("https://") and stream_pattern.fullmatch(o[8:]) for o in seen)) for s in hosts_of)
        if not on:
            continue
        for directive, sources in rule.items():
            if directive in ("summary_flag", "stream_host_pattern"):
                continue
            if directive == "frame-src":
                want[directive] = [s for s in want[directive] if s != "'none'"]
            want[directive] += [s for s in sources if s not in want[directive]]
    private = sorted(s for s in seen if s.startswith("https://")
                     and re.fullmatch(hosts["private_r2_endpoint_pattern"], s[8:]))
    stream = sorted(s for s in seen if s.startswith("https://") and stream_pattern.fullmatch(s[8:]))
    resolved = {}
    for directive, sources in want.items():
        out = []
        for s in sources:
            if s == "$ASSETS":
                out.append(f"https://{hosts['assets']}")
            elif s == "$PRIVATE_R2":
                out += private[:1] or ["<private R2 endpoint>"]
            elif "customer-<id>" in s:
                out += stream[:1] or [s]
            else:
                out.append(s)
        resolved[directive] = out
    return resolved, (private[0][8:] if private else None)


def csp_problems(baseline, flags, value):
    observed = parse_csp(value)
    want, private = expected_csp(baseline, flags, observed)
    problems = []
    forbidden = baseline["csp"]["forbidden_sources"]
    for directive, sources in observed.items():
        bad = [s for s in sources if s.lower() in forbidden]
        if bad:
            problems.append(f"{directive} allows {', '.join(bad)}")
    if observed.get("frame-ancestors") != ["'none'"]:
        problems.append(f"frame-ancestors is {' '.join(observed.get('frame-ancestors', [])) or 'missing'}, expected 'none'")
    names = set(observed) - {"report-uri", "report-to"}
    for name in sorted(set(want) - names):
        problems.append(f"directive {name} missing")
    for name in sorted(names - set(want)):
        problems.append(f"unexpected directive {name}")
    for name in sorted(set(want) & names):
        extra, missing = sorted(set(observed[name]) - set(want[name])), sorted(set(want[name]) - set(observed[name]))
        if extra:
            problems.append(f"{name} has unexpected {', '.join(extra)}")
        if missing:
            problems.append(f"{name} lacks {', '.join(missing)}")
    report = baseline["csp"].get("report_uri")
    if report and observed.get("report-uri") != [report]:
        problems.append(f"report-uri is {' '.join(observed.get('report-uri', [])) or 'missing'}, expected {report}")
    return problems, observed, private


@live_check
def headers_csp(check, ctx):
    home = _home_ok(ctx)
    value = live_http.header(home, "content-security-policy")
    if not value:
        return _result(check, "fail", "Content-Security-Policy missing on the home page", {})
    flags, source = _flags(ctx)
    problems, observed, _ = csp_problems(ctx["baseline"], flags, value)
    evidence = {"directives": observed, "flags_source": source}
    if _enabled(flags, "video") is None:
        evidence["video"] = "unknown without the summary: the Stream block must be wholly present or wholly absent"
    return _verdict(check, problems, "CSP directive set equals the baseline", evidence)


# --- cookies ---------------------------------------------------------------------------------------

def parse_set_cookie(value):
    """Name and attributes only; the value is dropped here and never stored."""
    parts = [p.strip() for p in value.split(";")]
    name = parts[0].split("=", 1)[0].strip()
    attrs = {}
    for p in parts[1:]:
        key, _, val = p.partition("=")
        attrs[key.strip().lower()] = val.strip()
    return name, attrs


@live_check
def cookies(check, ctx):
    rule, home = ctx["baseline"]["cookies"], _home_ok(ctx)
    page = _client(ctx).get(_site(ctx), SIGNIN_PAGE, {"Accept": "text/html"})
    seen = {}
    for resp in (home, page):
        for raw in live_http.headers_all(resp, "set-cookie"):
            name, attrs = parse_set_cookie(raw)
            seen[name] = attrs
    if not seen:
        raise _NotRun("no cookies were set to an anonymous visitor; cookie attributes not observable",
                      "no_cookies_observed")
    problems = []
    for name, attrs in seen.items():
        if name not in rule["names"]:
            problems.append(f"unexpected cookie {name}")
        if not name.startswith("__Host-"):
            problems.append(f"{name} lacks the __Host- prefix")
        if rule["secure"] and "secure" not in attrs:
            problems.append(f"{name} is not Secure")
        if name in rule["httponly"] and "httponly" not in attrs:
            problems.append(f"{name} is not HttpOnly")
        if attrs.get("samesite", "").lower() != rule["samesite"].lower():
            problems.append(f"{name} SameSite is {attrs.get('samesite')!r}, expected {rule['samesite']}")
        if not rule["domain_attribute"] and "domain" in attrs:
            problems.append(f"{name} carries a Domain attribute")
        if attrs.get("path") != rule["path"]:
            problems.append(f"{name} Path is {attrs.get('path')!r}, expected {rule['path']}")
    evidence = {"cookies": {n: sorted(a) for n, a in seen.items()}}  # attribute names only
    return _verdict(check, problems, "cookies use __Host- names with Secure, HttpOnly and SameSite Lax", evidence)


# --- robots.sitemap --------------------------------------------------------------------------------

@live_check
def robots_sitemap(check, ctx):
    base, client, site = ctx["baseline"], _client(ctx), _site(ctx)
    robots = client.get(site, "/robots.txt")
    if robots.status != 200:
        raise _Error(f"robots.txt answered HTTP {robots.status}", http_status=robots.status)
    lines = [ln.split("#", 1)[0].strip() for ln in robots.body.decode("utf-8", "replace").splitlines()]
    disallow = {ln.split(":", 1)[1].strip() for ln in lines if ln.lower().startswith("disallow:")}
    allow = {ln.split(":", 1)[1].strip() for ln in lines if ln.lower().startswith("allow:")}
    problems = [f"robots.txt does not disallow {p}" for p in base["robots_disallow"] if p not in disallow]
    problems += [f"robots.txt does not allow {p}" for p in base.get("robots_allow", []) if p not in allow]
    sitemap = _sitemap(ctx)
    evidence = {"disallow": sorted(disallow), "allow": sorted(allow), "sitemap_status": sitemap.status}
    if sitemap.status != 200:
        problems.append(f"sitemap.xml answered HTTP {sitemap.status}")
    else:
        try:
            root = ET.fromstring(sitemap.body)
        except ET.ParseError:
            raise _Error("sitemap.xml is not well-formed XML") from None
        locs = [el.text.strip() for el in root.iter() if el.tag.endswith("loc") and el.text]
        bad = []
        for loc in locs:
            prefix = f"https://{site}"
            path = loc[len(prefix):] if loc.startswith(prefix) else None
            if path is None or not SITEMAP_ALLOWED.fullmatch(path) or any(
                    s in path for s in base["sitemap_forbidden_substrings"]):
                bad.append(loc)
        evidence["sitemap_urls"] = len(locs)
        if bad:
            evidence["sitemap_rejected"] = bad[:10]
            problems.append(f"sitemap lists {len(bad)} URL(s) outside /titles/ and hubs")
    return _verdict(check, problems, "robots.txt and sitemap as baseline", evidence)


# --- access.anonymous ------------------------------------------------------------------------------

@live_check
def access_anonymous(check, ctx):
    client, site, cat = _client(ctx), _site(ctx), _catalog(ctx)
    zero = str(uuid.UUID(int=0))
    rev, eid = cat["revision_id"] or zero, cat["edition_id"]
    probes = [
        ("manifest", f"/api/v1/content/manifests/{rev}", PROTECTED_OK),
        ("mappings", f"/api/v1/content/mappings/{rev}", PROTECTED_OK),
        ("media_grant", "/api/v1/media/grants", GRANT_OK),
        ("package_grant", "/api/v1/content/packages/grants", GRANT_OK),
        ("play", f"/api/v1/media/play/{PROBE_TOKEN}", PROTECTED_OK),
        ("key", f"/api/v1/media/keys/{PROBE_TOKEN}", PROTECTED_OK),
        ("segment", f"/api/v1/media/segments/{PROBE_TOKEN}/0", PROTECTED_OK),
        ("local_asset", f"/api/v1/content/local-assets/{zero}", PROTECTED_OK),
        ("downloads", "/api/v1/me/downloads", PROTECTED_OK),
    ]
    problems, inconclusive, answers = [], [], {}
    for name, path, ok in probes:
        resp = client.get(site, path, {"Accept": "application/json"})
        answers[name] = resp.status
        if resp.status in ok:
            continue
        if resp.status == 429 or resp.status >= 500:
            inconclusive.append(f"{name} answered HTTP {resp.status}")
        else:
            problems.append(f"anonymous {name} answered HTTP {resp.status}")
    evidence = {"answers": answers, "catalog_discovered": cat["revision_id"] is not None}
    if cat["revision_id"]:
        resp = client.get(site, f"/api/v1/content/previews/{rev}", {"Accept": "application/json"})
        data = live_http.json_body(resp) if resp.status == 200 else None
        evidence["preview"] = {"status": resp.status,
                               "full_content_included": data.get("full_content_included") if isinstance(data, dict) else None}
        if resp.status == 200 and (not isinstance(data, dict) or data.get("full_content_included") is not False):
            problems.append("anonymous preview does not report full_content_included:false")
    else:
        evidence["preview"] = "unmeasured: no public edition discovered"
    if eid and len(cat["units"]) > 1:
        page = client.get(site, f"/en/read/{eid}/{cat['units'][-1]}/", {"Accept": "text/html"})
        text = page.body.decode("utf-8", "replace") if page.body else ""
        boot = re.search(r'<script id="reader-bootstrap" type="application/json">(.*?)</script>', text, re.S)
        flags = None
        if boot:
            try:
                data = json.loads(boot.group(1))
                flags = {"preview": data.get("preview"), "authenticated": data.get("authenticated")}
            except ValueError:
                flags = None
        evidence["reader_page"] = {"status": page.status, "bootstrap": flags}
        if page.status == 200 and (flags is None or flags["preview"] is not True or flags["authenticated"] is not False):
            problems.append("anonymous reader page for a later unit is not marked preview-only")
        elif page.status not in (200, 301, 302, 303, 307, 308) + PROTECTED_OK:
            inconclusive.append(f"reader page answered HTTP {page.status}")
    else:
        evidence["reader_page"] = "unmeasured: no edition with more than one unit discovered"
    if problems:
        return _result(check, "fail", "; ".join(problems), {**evidence, "problems": problems})
    if inconclusive:
        return _result(check, "error", "; ".join(inconclusive), {**evidence, "reason": "inconclusive"})
    return _result(check, "pass", "anonymous calls are refused; previews stay previews", evidence)


# --- access.origin_bypass --------------------------------------------------------------------------

@live_check
def access_origin_bypass(check, ctx):
    hosts = ctx["baseline"]["hosts"]
    resp = _client(ctx).get(hosts["origin"], HOME_PATH, {"Accept": "application/json"})
    data = live_http.json_body(resp)
    code = data.get("code") if isinstance(data, dict) else None
    evidence = {"status": resp.status, "code": code}
    if resp.status == 403 and code == hosts["origin_forbidden_code"]:
        return _result(check, "pass", "Render origin refuses requests without the origin header", evidence)
    if resp.status in (429,) or resp.status >= 500:
        return _result(check, "error", f"origin answered HTTP {resp.status}", {**evidence, "reason": "inconclusive"})
    return _result(check, "fail", f"Render origin without the origin header answered HTTP {resp.status} "
                                  f"(code {code!r}), expected 403 origin_forbidden", evidence)


# --- access.private_bucket -------------------------------------------------------------------------

@live_check
def access_private_bucket(check, ctx):
    home = _home_ok(ctx)
    flags, _ = _flags(ctx)
    _, _, host = csp_problems(ctx["baseline"], flags, live_http.header(home, "content-security-policy") or "")
    if not host:
        raise _NotRun("the private R2 endpoint is not named in the site's CSP; nothing to probe",
                      "private_endpoint_unknown")
    resp = _client(ctx).get(host, "/")
    evidence = {"host": "<account>.r2.cloudflarestorage.com", "status": resp.status}
    if resp.status in (400, 403):
        return _result(check, "pass", f"anonymous GET to the private endpoint answered {resp.status}", evidence)
    return _result(check, "fail", f"anonymous GET to the private R2 endpoint answered HTTP {resp.status}", evidence)


# --- grant.expiry ----------------------------------------------------------------------------------

@live_check
def grant_expiry(check, ctx):
    # Needs a member sign-in and a grant POST; the live client allows no POST but the reserved sign-in probe.
    raise _NotRun("grant.expiry needs a member sign-in and a grant POST, which the GET-only live client refuses",
                  "post_not_permitted")


# --- ratelimit.respond -----------------------------------------------------------------------------

def _rate_headers(resp):
    return all(live_http.header(resp, n) is not None for n in ("ratelimit-limit", "ratelimit-remaining",
                                                                  "ratelimit-reset"))


@live_check
def ratelimit_respond(check, ctx):
    client, site = _client(ctx), _site(ctx)
    attempts = ctx["baseline"]["thresholds"]["signin_probe_attempts"]
    problems, evidence = [], {}
    statuses, limited = [], None
    for _ in range(attempts):
        resp = client.signin_probe()
        statuses.append(resp.status)
        if resp.status == 429:
            limited = resp
            break
    evidence["signin_statuses"] = statuses
    if limited is None:
        problems.append(f"{attempts} failed sign-ins for the monitor identity did not answer 429")
    elif not _rate_headers(limited):
        problems.append("sign-in 429 lacks RateLimit-* headers")
    nonce, burst = uuid.uuid4().hex[:12], None
    for i in range(PUBLIC_READ_LIMIT + 5):
        resp = client.get(site, f"/api/v1/catalog/collections?monitor={nonce}-{i}", {"Accept": "application/json"})
        if resp.status == 429:
            burst = (i + 1, resp)
            break
    if burst is None:
        problems.append(f"{PUBLIC_READ_LIMIT + 5} public_read requests did not answer 429")
    else:
        evidence["public_read_429_after"] = burst[0]
        if not _rate_headers(burst[1]):
            problems.append("public_read 429 lacks RateLimit-* headers")
    return _verdict(check, problems, "sign-in and public_read limits answer 429 with RateLimit-* headers", evidence)


# --- summary.flags / summary.activity --------------------------------------------------------------

def _compare(expected, actual, prefix=""):
    problems = []
    for key, want in expected.items():
        path = f"{prefix}{key}"
        if isinstance(want, dict):
            sub = actual.get(key) if isinstance(actual, dict) else None
            if not isinstance(sub, dict):
                problems.append(f"{path} missing")
            else:
                problems += _compare(want, sub, path + ".")
        elif not isinstance(actual, dict) or key not in actual:
            problems.append(f"{path} missing")
        elif actual[key] != want or type(actual[key]) is not type(want):
            problems.append(f"{path} is {actual[key]!r}, expected {want!r}")
    return problems


@_guarded
def summary_flags(check, ctx):
    expected = dict(ctx["baseline"]["summary_expected"])
    offline_rule = expected.pop("offline_text_audio_requires")
    summary = _summary(ctx)
    problems = _compare(expected, summary)
    feats = summary.get("features") if isinstance(summary.get("features"), dict) else {}
    offline = feats.get("offline_text_audio")
    if offline is True:
        if summary.get("offline_storage") != offline_rule["offline_storage"]:
            problems.append(f"offline is on with offline_storage {summary.get('offline_storage')!r}, "
                            f"expected {offline_rule['offline_storage']!r} (Task A6)")
        days = summary.get("offline_licence_max_days")
        if not isinstance(days, (int, float)) or isinstance(days, bool) or days > offline_rule["offline_licence_max_days"]:
            problems.append(f"offline is on with offline_licence_max_days {days!r}, "
                            f"at most {offline_rule['offline_licence_max_days']} allowed")
    elif offline is not False:
        problems.append("features.offline_text_audio missing")
    keep = ("schema_version", "environment", "debug", "features", "free_access", "razorpay", "paddle",
            "security_event_logging", "staff_mfa_required", "media_storage", "content_ledger",
            "runtime_role_is_owner", "pending_migrations", "staff", "offline_storage", "offline_licence_max_days")
    evidence = {k: summary.get(k) for k in keep if k in summary}
    return _verdict(check, problems, "app summary flags equal the baseline", evidence)


@_guarded
def summary_activity(check, ctx):
    limits = ctx["baseline"]["thresholds"]["activity"]
    last = _summary(ctx).get("last_24h")
    if not isinstance(last, dict):
        return _result(check, "fail", "app summary has no last_24h activity", {})
    csp = last.get("csp_reports")
    values = {k: last.get(k) for k in ("content_holds_new", "content_holds_active", "webhook_signature_failures",
                                       "security_alerts_pending")}
    values["csp_reports_total"] = sum(v for v in csp.values() if isinstance(v, int)) if isinstance(csp, dict) else None
    problems, unmeasured = [], []
    for key, limit in limits.items():
        value = values.get(key)
        if value is None:
            unmeasured.append(key)
        elif not isinstance(value, int) or value > limit:
            problems.append(f"{key} is {value!r} in the last 24 h (threshold {limit})")
    evidence = {"values": values, "rate_limited": last.get("rate_limited"),
                "csp_reports": csp if isinstance(csp, dict) else None, "unmeasured": unmeasured}
    note = f" ({', '.join(unmeasured)} not recorded by the app)" if unmeasured else ""
    return _verdict(check, problems, f"activity within thresholds{note}", evidence)


# --- repo.sw ---------------------------------------------------------------------------------------

SW_FORBIDDEN = ("/api/", "/read/", "/listen/", "/watch/", "/play/")


def _function_body(source, opener):
    start = source.find(opener)
    if start < 0:
        return None
    i, depth = source.index("{", start), 0
    for j in range(i, len(source)):
        depth += {"{": 1, "}": -1}.get(source[j], 0)
        if depth == 0:
            return source[i:j + 1]
    return None


def sw_problems(worker, view):
    """Static rules: the worker writes to Cache Storage only while precaching ASSETS, and the served
    ASSETS list (web/views.py service_worker) holds only static release files and the offline page."""
    problems = []
    precache = _function_body(worker, "async function precache(")
    if precache is None:
        return ["offline worker has no precache() function"]
    writes = len(re.findall(r"\.(put|add|addAll)\(", worker))
    inside = len(re.findall(r"\.(put|add|addAll)\(", precache))
    if writes != inside:
        problems.append(f"{writes - inside} Cache Storage write(s) outside precache()")
    if not re.search(r"ASSETS\.map\(", precache):
        problems.append("precache() does not iterate the fixed ASSETS list")
    literals = re.findall(r"\"([^\"\n]*)\"|'([^'\n]*)'|`([^`]*)`", worker)
    for groups in literals:
        text = next(g for g in groups if g is not None)
        hit = [p for p in SW_FORBIDDEN if p in text]
        if hit:
            problems.append(f"worker names a private path ({', '.join(hit)})")
    if "def service_worker(" not in view:
        return problems + ["web/views.py has no service_worker view"]
    body = view
    if 'name.startswith("maison/")' not in body:
        problems.append("service_worker view no longer refuses non-static asset names")
    for listed in re.findall(r"assets\s*\+=\s*\[([^\]]*)\]", body):
        for path in re.findall(r"\"([^\"]*)\"|'([^']*)'", listed):
            text = path[0] or path[1]
            if any(p in text for p in SW_FORBIDDEN):
                problems.append(f"service_worker precaches {text}")
    return problems


def _sw_view_source(view_text):
    start = view_text.find("def service_worker(")
    if start < 0:
        return view_text
    rest = view_text[start:]
    end = re.search(r"\n(?:def |@)", rest[1:])
    return rest[:end.start() + 1] if end else rest


@_guarded
def repo_sw(check, ctx):
    root = Path(ctx.get("repo_root") or REPO_ROOT)
    worker_path, view_path = root / "static/maison/offline-worker.js", root / "web/views.py"
    if not worker_path.is_file() or not view_path.is_file():
        raise _Error("offline worker or web/views.py not found")
    worker = worker_path.read_text(encoding="utf-8")
    view = _sw_view_source(view_path.read_text(encoding="utf-8"))
    problems = sw_problems(worker, view)
    evidence = {"worker": "static/maison/offline-worker.js", "view": "web/views.py service_worker",
                "forbidden": list(SW_FORBIDDEN)}
    return _verdict(check, problems, "service worker caches only the public shell", evidence)


RUNNERS = {
    "tls.cert": tls_cert,
    "headers.core": headers_core,
    "headers.csp": headers_csp,
    "cookies": cookies,
    "robots.sitemap": robots_sitemap,
    "access.anonymous": access_anonymous,
    "access.origin_bypass": access_origin_bypass,
    "access.private_bucket": access_private_bucket,
    "grant.expiry": grant_expiry,
    "ratelimit.respond": ratelimit_respond,
    "summary.flags": summary_flags,
    "summary.activity": summary_activity,
    "repo.sw": repo_sw,
}
