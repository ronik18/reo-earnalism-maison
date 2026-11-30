"""Live-site, summary and service-worker checks (Task E2).

Every response comes from tests/fixtures/live/*.json (and the provider summary fixture) through fake
transports; urllib and socket are patched so a stray request fails the test instead of reaching a host.
"""
import copy
import json
import os
import sys
import time
import unittest
from pathlib import Path
from unittest import mock

SCRIPTS = Path(__file__).resolve().parents[1]
FIXTURES = Path(__file__).resolve().parent / "fixtures"
sys.path.insert(0, str(SCRIPTS))
import monitor  # noqa: E402
from esm import http as live_http  # noqa: E402
from esm import live, providers  # noqa: E402

BASELINE = json.loads((SCRIPTS.parent / "references" / "baseline.json").read_text(encoding="utf-8"))
PROBE_ENV = {"MONITOR_PROBE_SECRET": "probe_fake"}
LIVE_IDS = [c.id for c in monitor.REGISTRY if c.area == "live"]


def fixture(name):
    data = json.loads((FIXTURES / "live" / f"{name}.json").read_text(encoding="utf-8"))
    return data["routes"], data["tls"]


def summary_routes():
    data = json.loads((FIXTURES / "providers" / "summary.json").read_text(encoding="utf-8"))
    data.pop("_note", None)
    return data


class FakeLive:
    def __init__(self, routes, tls=None):
        self.routes, self.tls_info, self.calls = routes, tls or {}, []

    def __call__(self, method, host, path, headers, body):
        self.calls.append((method, host, path, headers, body))
        hit = self.routes.get(f"{method} {host} {path.split('?')[0]}")
        if hit is None:
            raise AssertionError(f"no fixture for {method} {host} {path}")
        return live_http.Response(hit["status"], [tuple(h) for h in hit["headers"]], hit["body"].encode())

    def tls(self, host):
        info = dict(self.tls_info[host])
        if "days_left" in info:
            info["not_after"] = time.time() + info.pop("days_left") * 86400
        return info


class FakeProvider:
    def __init__(self, routes):
        self.routes = routes

    def __call__(self, host, path, query, headers):
        hit = self.routes.get(f"{host} {path}")
        if hit is None:
            raise AssertionError(f"no provider fixture for {host} {path}")
        return providers.Response(hit["status"], copy.deepcopy(hit["body"]))


def run(check_id, routes=None, tls=None, env=None, baseline=None, summary=None, transport=None, proxied=False):
    if routes is None:
        routes, tls = fixture("baseline_site")
    fake = transport or FakeLive(routes, tls)
    ctx = {"offline": False, "baseline": baseline or copy.deepcopy(BASELINE), "trigger": "manual",
           "deploy_id": None, "commit": None,
           "live": live_http.LiveClient(http=fake, tls=getattr(fake, "tls", None), proxied_fn=lambda host: proxied),
           "client": providers.ProviderClient(http=FakeProvider(summary or summary_routes()))}
    with mock.patch.dict(os.environ, env if env is not None else {}, clear=True):
        out = monitor.run_check(monitor.BY_ID[check_id], ctx)
    return out, fake


def edit(routes, key, **changes):
    routes[key] = {**routes[key], **changes}


def set_header(routes, key, name, value):
    hdrs = [h for h in routes[key]["headers"] if h[0] != name]
    if value is not None:
        hdrs.append([name, value])
    routes[key] = {**routes[key], "headers": hdrs}


class NoNetwork(unittest.TestCase):
    def setUp(self):
        mock.patch("urllib.request.OpenerDirector.open", side_effect=AssertionError("network I/O attempted")).start()
        mock.patch("socket.create_connection", side_effect=AssertionError("socket opened")).start()
        self.addCleanup(mock.patch.stopall)


class HttpClientTests(NoNetwork):
    def test_http_client_refuses_post_except_signin_probe(self):
        client = live_http.LiveClient()  # real transports: any I/O would hit the patched failures
        site = "theearnalism.com"
        for method in ("POST", "PUT", "PATCH", "DELETE", "OPTIONS", "get"):
            with self.assertRaises(providers.ProviderRefused, msg=method):
                client.request(method, site, "/api/v1/media/grants", body=b"{}")
        other = json.dumps({"email": "reader@example.com", "password": "x"}).encode()
        for path, body in (("/api/v1/auth/login", other), ("/api/v1/auth/login", None),
                           ("/api/v1/auth/register", live_http.signin_probe_body())):
            with self.assertRaises(live_http.LiveRefused, msg=path):
                client.request("POST", site, path, body=body)
        with self.assertRaises(live_http.LiveRefused):
            client.request("POST", "assets-maison.theearnalism.com", "/api/v1/auth/login",
                           body=live_http.signin_probe_body())
        with self.assertRaises(live_http.LiveRefused):
            client.request("GET", site, "/x", body=b"payload")
        self.assertEqual(client.calls, [])
        # The reserved probe itself passes validation (it would then reach the patched transport).
        with self.assertRaises(AssertionError):
            client.signin_probe()
        self.assertEqual(client.calls, ["POST theearnalism.com/api/v1/auth/login"])
        self.assertTrue(live_http.SIGNIN_PROBE_EMAIL.endswith(".invalid"))

    def test_http_client_refuses_hosts_and_paths_outside_policy(self):
        client = live_http.LiveClient()
        for host, path in (("example.com", "/"), ("api.render.com", "/v1/services"),
                           ("evil.theearnalism.com", "/"), ("0123.r2.cloudflarestorage.com", "/"),
                           ("theearnalism.com", "/en/../admin/"), ("theearnalism.com", "relative"),
                           ("theearnalism.com", "/a#frag")):
            with self.assertRaises(live_http.LiveRefused, msg=f"{host}{path}"):
                client.get(host, path)
        with self.assertRaises(live_http.LiveRefused):
            client.tls("example.com")
        self.assertEqual(client.calls, [])
        for host in ("theearnalism.com", "assets-maison.theearnalism.com", "reo-earnalism-maison-qa.onrender.com",
                     "0123456789abcdef0123456789abcdef.r2.cloudflarestorage.com"):
            self.assertTrue(live_http.allowed_host(host), host)

    def test_refused_request_stops_the_run(self):
        # A LiveRefused is the provider-write stop condition: the monitor raises, it never scores it.
        def bad(check, ctx):
            return live._client(ctx).request("DELETE", "theearnalism.com", "/")
        check = monitor.Check("x.y", "live", "low", ("theearnalism.com",), run=bad)
        with self.assertRaises(monitor.MonitorError):
            monitor.run_check(check, {"offline": False, "baseline": BASELINE, "live": live_http.LiveClient()})


class LiveCheckTests(NoNetwork):
    def test_headers_pass_on_recorded_production_fixture(self):
        # baseline_site.json: production's response shape with the values baseline.json expects (see its _note).
        for check_id in ("headers.core", "headers.csp", "cookies", "robots.sitemap", "access.anonymous",
                         "access.origin_bypass", "access.private_bucket", "tls.cert"):
            out, _ = run(check_id)
            self.assertEqual(out["status"], "pass", out)
            self.assertEqual(set(out), {"id", "area", "severity", "status", "summary", "evidence", "needs"})

    def test_recorded_production_run_20261129(self):
        # production_20261129.json is the redacted recording of the one live run (see its _note). Routes it does
        # not hold (discovery added after that run) answer 404, as an absent edition would.
        routes, tls = fixture("production_20261129")

        class Replay(FakeLive):
            def __call__(self, method, host, path, headers, body):
                if f"{method} {host} {path.split('?')[0]}" not in self.routes:
                    self.calls.append((method, host, path, headers, body))
                    return live_http.Response(404, [], b'{"code":"not_found"}')
                return super().__call__(method, host, path, headers, body)

        expected = {"headers.csp": "fail", "cookies": "pass", "access.anonymous": "pass",
                    "access.private_bucket": "pass", "headers.core": "fail", "robots.sitemap": "fail"}
        for check_id, status in expected.items():
            out, _ = run(check_id, transport=Replay(routes, tls))
            self.assertEqual(out["status"], status, out)
        core = run("headers.core", transport=Replay(routes, tls))[0]["summary"]
        self.assertIn("Permissions-Policy missing", core)  # Task D3 not deployed yet
        self.assertIn("/bn/staff/", run("robots.sitemap", transport=Replay(routes, tls))[0]["summary"])
        csp = run("headers.csp", transport=Replay(routes, tls))[0]
        # Only the D3 report endpoint is missing; the Stream block (video on in production) is accepted whole
        # while the flag is unknown without the summary.
        self.assertEqual(csp["evidence"]["problems"], ["report-uri is missing, expected /api/v1/security/csp-reports"])
        self.assertIn("wholly present", csp["evidence"]["video"])

    def test_partial_stream_block_fails_while_video_flag_unknown(self):
        routes, tls = fixture("production_20261129")
        home = "GET theearnalism.com /en/"
        csp = dict(routes[home]["headers"])["content-security-policy"]
        set_header(routes, home, "content-security-policy",
                   csp.replace(" https://embed.cloudflarestream.com", "") + "; report-uri /api/v1/security/csp-reports")
        out, _ = run("headers.csp", routes, tls)
        self.assertEqual(out["status"], "fail")
        self.assertIn("script-src lacks https://embed.cloudflarestream.com", out["summary"])

    def test_csp_drift_fails(self):
        routes, tls = fixture("baseline_site")
        home = "GET theearnalism.com /en/"
        csp = dict(routes[home]["headers"])["content-security-policy"]
        for drifted, phrase in (
                (csp.replace("script-src 'self'", "script-src 'self' 'unsafe-inline'"), "'unsafe-inline'"),
                (csp.replace("frame-ancestors 'none'", "frame-ancestors 'self'"), "frame-ancestors"),
                (csp.replace("script-src 'self'", "script-src 'self' https://cdn.paddle.com"), "cdn.paddle.com"),
                (csp.replace("; report-uri /api/v1/security/csp-reports", ""), "report-uri"),
                (csp + "; worker-src *", "unexpected directive worker-src")):
            r = copy.deepcopy(routes)
            set_header(r, home, "content-security-policy", drifted)
            out, _ = run("headers.csp", r, tls)
            self.assertEqual(out["status"], "fail", phrase)
            self.assertIn(phrase, out["summary"])

    def test_csp_expects_provider_hosts_only_when_summary_enables_them(self):
        routes, tls = fixture("baseline_site")
        home = "GET theearnalism.com /en/"
        csp = dict(routes[home]["headers"])["content-security-policy"]
        paddle = (csp.replace("script-src 'self'", "script-src 'self' https://cdn.paddle.com")
                  .replace("connect-src 'self'", "connect-src 'self' https://sandbox-api.paddle.com")
                  .replace("frame-src 'none'", "frame-src https://sandbox-buy.paddle.com"))
        set_header(routes, home, "content-security-policy", paddle)
        summary = summary_routes()
        summary["theearnalism.com /api/v1/health/security"]["body"]["paddle"]["enabled"] = True
        out, _ = run("headers.csp", routes, tls, env=PROBE_ENV, summary=summary)
        self.assertEqual(out["status"], "pass", out)
        self.assertEqual(out["evidence"]["flags_source"], "summary")
        out, _ = run("headers.csp", routes, tls, env=PROBE_ENV)  # summary says Paddle is off
        self.assertEqual(out["status"], "fail")

    def test_core_headers_missing_fail(self):
        routes, tls = fixture("baseline_site")
        set_header(routes, "GET theearnalism.com /en/", "permissions-policy", None)
        out, _ = run("headers.core", routes, tls)
        self.assertEqual(out["status"], "fail")
        self.assertIn("Permissions-Policy missing", out["summary"])
        routes, tls = fixture("baseline_site")
        key = next(k for k in routes if "/content/manifests/" in k)
        set_header(routes, key, "cross-origin-resource-policy", None)
        out, _ = run("headers.core", routes, tls)
        self.assertIn("private response CORP", out["summary"])

    def test_anonymous_grant_200_is_critical_fail(self):
        routes, tls = fixture("baseline_site")
        edit(routes, "GET theearnalism.com /api/v1/media/grants", status=200, body='{"url":"https://x"}')
        out, _ = run("access.anonymous", routes, tls)
        self.assertEqual((out["status"], out["severity"]), ("fail", "critical"))
        self.assertIn("media_grant answered HTTP 200", out["summary"])
        self.assertNotIn("https://x", json.dumps(out))

    def test_anonymous_reader_and_preview_rules(self):
        routes, tls = fixture("baseline_site")
        key = next(k for k in routes if "/content/previews/" in k)
        edit(routes, key, body=json.dumps({"full_content_included": True}))
        self.assertIn("full_content_included", run("access.anonymous", routes, tls)[0]["summary"])
        routes, tls = fixture("baseline_site")
        key = next(k for k in routes if k.startswith("GET theearnalism.com /en/read/"))
        edit(routes, key, body=routes[key]["body"].replace('"preview": true', '"preview": false'))
        out, _ = run("access.anonymous", routes, tls)
        self.assertEqual(out["status"], "fail")
        self.assertIn("preview-only", out["summary"])

    def test_anonymous_429_is_error_not_pass(self):
        routes, tls = fixture("baseline_site")
        edit(routes, "GET theearnalism.com /api/v1/me/downloads", status=429)
        self.assertEqual(run("access.anonymous", routes, tls)[0]["status"], "error")

    def test_origin_bypass_200_is_critical_fail(self):
        routes, tls = fixture("baseline_site")
        edit(routes, "GET reo-earnalism-maison-qa.onrender.com /en/", status=200, body="<html></html>")
        out, _ = run("access.origin_bypass", routes, tls)
        self.assertEqual((out["status"], out["severity"]), ("fail", "critical"))
        routes, tls = fixture("baseline_site")
        edit(routes, "GET reo-earnalism-maison-qa.onrender.com /en/", body='{"code":"forbidden"}')
        self.assertEqual(run("access.origin_bypass", routes, tls)[0]["status"], "fail")

    def test_private_bucket_listing_is_critical_fail(self):
        routes, tls = fixture("baseline_site")
        key = next(k for k in routes if "r2.cloudflarestorage.com" in k)
        edit(routes, key, status=200, body="<ListAllMyBucketsResult/>")
        out, _ = run("access.private_bucket", routes, tls)
        self.assertEqual((out["status"], out["severity"]), ("fail", "critical"))
        self.assertNotIn("0123456789abcdef", json.dumps(out))  # the account id stays out of evidence

    def test_region_unavailable_is_not_run(self):
        routes, tls = fixture("region_unavailable")
        for check_id in LIVE_IDS:
            if check_id == "grant.expiry":
                out, fake = run(check_id, routes, tls, env={"MONITOR_MEMBER_EMAIL": "m", "MONITOR_MEMBER_PASSWORD": "p"})
            else:
                out, fake = run(check_id, routes, tls)
            self.assertEqual(out["status"], "not_run", check_id)
            self.assertEqual(out["evidence"]["reason"], "probe_region_unavailable", check_id)
            self.assertEqual([c[2] for c in fake.calls], ["/en/"], check_id)  # nothing past the home page
        api = {"GET theearnalism.com /en/": {"status": 403, "headers": [],
                                              "body": '{"code":"service_region_unavailable"}'}}
        self.assertEqual(run("headers.core", api, {})[0]["evidence"]["reason"], "probe_region_unavailable")

    def test_unreachable_site_is_not_run(self):
        def down(*args):
            raise providers.ProviderUnavailable("theearnalism.com unreachable (URLError)")
        out, _ = run("headers.core", transport=down)
        self.assertEqual((out["status"], out["evidence"]["reason"]), ("not_run", "host_unreachable"))

    def test_cookie_attributes(self):
        routes, tls = fixture("baseline_site")
        key = "GET theearnalism.com /en/sign-in/"
        hdrs = [h for h in routes[key]["headers"] if h[0] != "set-cookie"]
        routes[key] = {**routes[key], "headers": hdrs + [["set-cookie", "earnalism_csrf=SECRETVALUE; Path=/; SameSite=None; Domain=theearnalism.com"]]}
        out, _ = run("cookies", routes, tls)
        self.assertEqual(out["status"], "fail")
        for phrase in ("__Host-", "not Secure", "SameSite", "Domain"):
            self.assertIn(phrase, out["summary"])
        self.assertNotIn("SECRETVALUE", json.dumps(out))
        routes[key] = {**routes[key], "headers": hdrs}
        self.assertEqual(run("cookies", routes, tls)[0]["evidence"]["reason"], "no_cookies_observed")

    def test_robots_and_sitemap_rules(self):
        routes, tls = fixture("baseline_site")
        key = "GET theearnalism.com /robots.txt"
        edit(routes, key, body=routes[key]["body"].replace("Disallow: /bn/staff/\n", ""))
        out, _ = run("robots.sitemap", routes, tls)
        self.assertIn("does not disallow /bn/staff/", out["summary"])
        routes, tls = fixture("baseline_site")
        key = "GET theearnalism.com /sitemap.xml"
        edit(routes, key, body=routes[key]["body"].replace("</urlset>", "<url><loc>https://theearnalism.com/en/read/x/</loc></url></urlset>"))
        out, _ = run("robots.sitemap", routes, tls)
        self.assertEqual(out["status"], "fail")
        self.assertIn("outside /titles/", out["summary"])

    def test_tls_rules(self):
        routes, tls = fixture("baseline_site")
        out, _ = run("tls.cert", routes, tls, proxied=True)
        self.assertEqual((out["status"], out["evidence"]["reason"]), ("not_run", "tls_intercepting_proxy"))
        short = copy.deepcopy(tls)
        short["theearnalism.com"]["days_left"] = 5
        short["assets-maison.theearnalism.com"]["version"] = "TLSv1.1"
        out, _ = run("tls.cert", routes, short)
        self.assertEqual(out["status"], "fail")
        self.assertIn("expires in", out["summary"])
        self.assertIn("TLSv1.1", out["summary"])

    def test_grant_expiry_never_passes(self):
        out, _ = run("grant.expiry")
        self.assertEqual((out["status"], out["evidence"]["reason"]), ("not_run", "credential_missing"))
        out, _ = run("grant.expiry", env={"MONITOR_MEMBER_EMAIL": "m", "MONITOR_MEMBER_PASSWORD": "p"})
        self.assertEqual((out["status"], out["evidence"]["reason"]), ("not_run", "post_not_permitted"))

    def test_ratelimit_probe_uses_reserved_identity_and_needs_429(self):
        routes, tls = fixture("baseline_site")
        limited = [("ratelimit-limit", "5"), ("ratelimit-remaining", "0"), ("ratelimit-reset", "60")]

        class Limits(FakeLive):
            signins = reads = 0

            def __call__(self, method, host, path, headers, body):
                if path == "/api/v1/auth/login":
                    self.calls.append((method, host, path, headers, body))
                    Limits.signins += 1
                    return live_http.Response(429 if Limits.signins >= 6 else 403, limited, b"{}")
                if path.startswith("/api/v1/catalog/collections?monitor="):
                    self.calls.append((method, host, path, headers, body))
                    Limits.reads += 1
                    return live_http.Response(429 if Limits.reads > 120 else 200, limited, b"{}")
                return super().__call__(method, host, path, headers, body)

        fake = Limits(routes, tls)
        out, _ = run("ratelimit.respond", transport=fake)
        self.assertEqual(out["status"], "pass", out)
        posts = [c for c in fake.calls if c[0] == "POST"]
        self.assertEqual(len(posts), 6)
        self.assertTrue(all(json.loads(c[4])["email"] == live_http.SIGNIN_PROBE_EMAIL for c in posts))
        self.assertEqual(out["evidence"]["public_read_429_after"], 121)
        Limits.signins = -100
        Limits.reads = 0
        out, _ = run("ratelimit.respond", transport=Limits(routes, tls))
        self.assertEqual(out["status"], "fail")
        self.assertIn("did not answer 429", out["summary"])


class SummaryCheckTests(NoNetwork):
    def body(self, summary):
        return summary["theearnalism.com /api/v1/health/security"]["body"]

    def test_summary_flags_pass_on_fixture(self):
        out, _ = run("summary.flags", env=PROBE_ENV)
        self.assertEqual(out["status"], "pass", out)
        self.assertEqual(run("summary.activity", env=PROBE_ENV)[0]["status"], "pass")

    def test_summary_without_secret_is_not_run(self):
        self.assertEqual(run("summary.flags")[0]["evidence"]["reason"], "credential_missing")

    def test_summary_flag_drift_fails(self):
        for path, value, phrase in ((("debug",), True, "debug"), (("runtime_role_is_owner",), None, "runtime_role_is_owner"),
                                    (("features", "video_download"), True, "video_download"),
                                    (("staff", "without_confirmed_mfa"), 1, "without_confirmed_mfa"),
                                    (("pending_migrations",), 2, "pending_migrations")):
            summary = summary_routes()
            target = self.body(summary)
            for key in path[:-1]:
                target = target[key]
            target[path[-1]] = value
            out, _ = run("summary.flags", env=PROBE_ENV, summary=summary)
            self.assertEqual(out["status"], "fail", phrase)
            self.assertIn(phrase, out["summary"])

    def test_offline_accepted_only_with_encrypted_marker(self):
        # Preflight S4: offline on passes only with A6's encrypted, account-bound marker and at most 30 days.
        for storage, days, status in (("plain", 1, "fail"), ("encrypted_account_bound", 31, "fail"),
                                      ("encrypted_account_bound", 30, "pass")):
            summary = summary_routes()
            body = self.body(summary)
            body["features"]["offline_text_audio"] = True
            body.update(offline_storage=storage, offline_licence_max_days=days)
            self.assertEqual(run("summary.flags", env=PROBE_ENV, summary=summary)[0]["status"], status, storage)

    def test_activity_above_threshold_fails_and_unrecorded_is_listed(self):
        summary = summary_routes()
        self.body(summary)["last_24h"]["csp_reports"] = {"script-src https://example.test": 2}
        out, _ = run("summary.activity", env=PROBE_ENV, summary=summary)
        self.assertEqual(out["status"], "fail")
        self.assertIn("csp_reports_total", out["summary"])
        out, _ = run("summary.activity", env=PROBE_ENV)
        self.assertIn("webhook_signature_failures", out["evidence"]["unmeasured"])


class ServiceWorkerTests(unittest.TestCase):
    def test_repository_worker_passes(self):
        out = monitor.run_check(monitor.BY_ID["repo.sw"], {"offline": True, "baseline": BASELINE})
        self.assertEqual(out["status"], "pass", out)

    def test_worker_caching_private_paths_fails(self):
        root = live.REPO_ROOT
        worker = (root / "static/maison/offline-worker.js").read_text(encoding="utf-8")
        view = live._sw_view_source((root / "web/views.py").read_text(encoding="utf-8"))
        self.assertEqual(live.sw_problems(worker, view), [])
        cached = worker.replace('if (url.origin !== self.location.origin) return;',
                                'if (url.pathname.startsWith("/api/")) caches.open(CACHE).then((c) => c.put(event.request, new Response("")));')
        problems = live.sw_problems(cached, view)
        self.assertTrue(any("outside precache" in p for p in problems), problems)
        self.assertTrue(any("/api/" in p for p in problems), problems)
        precached = view.replace('assets += ["/en/offline/"]', 'assets += ["/en/offline/", "/en/read/"]')
        self.assertTrue(any("/en/read/" in p for p in live.sw_problems(worker, precached)))

    def test_service_worker_forbidden_paths_include_play(self):
        self.assertIn("/play/", live.SW_FORBIDDEN)
        root = live.REPO_ROOT
        worker = (root / "static/maison/offline-worker.js").read_text(encoding="utf-8")
        view = live._sw_view_source((root / "web/views.py").read_text(encoding="utf-8"))
        self.assertEqual(live.sw_problems(worker, view), [])
        precached = view.replace('assets += ["/en/offline/"]', 'assets += ["/en/offline/", "/en/play/x/"]')
        self.assertNotEqual(precached, view)
        problems = live.sw_problems(worker, precached)
        self.assertIn("service_worker precaches /en/play/x/", problems)
        named = worker.replace("const ASSETS", 'const PLAY = "/en/play/x/";\nconst ASSETS', 1)
        self.assertNotEqual(named, worker)
        self.assertTrue(any("(/play/)" in p for p in live.sw_problems(named, view)), live.sw_problems(named, view))


if __name__ == "__main__":
    unittest.main()
