"""Provider checks (Task E3): GET-only allowlisted client and the Render/Neon/Cloudflare/payment/GitHub rules.

Every response comes from tests/fixtures/providers/*.json through a fake transport; no test opens a socket
or runs gh. The client tests patch urllib and subprocess to prove a refused request never reaches them.
"""
import copy
import datetime as _dt
import json
import os
import sys
import unittest
from pathlib import Path
from unittest import mock

SCRIPTS = Path(__file__).resolve().parents[1]
FIXTURES = Path(__file__).resolve().parent / "fixtures" / "providers"
sys.path.insert(0, str(SCRIPTS))
import monitor  # noqa: E402
from esm import providers  # noqa: E402

BASELINE = json.loads((SCRIPTS.parent / "references" / "baseline.json").read_text(encoding="utf-8"))
REPO = "/repos/ronik18/reo-earnalism-maison"
ENV = {"MONITOR_RENDER_API_KEY": "rnd_fake", "MONITOR_NEON_API_KEY": "napi_fake",
       "MONITOR_CLOUDFLARE_TOKEN": "cf_fake", "MONITOR_PADDLE_API_KEY": "pdl_sdbx_apikey_fake",
       "MONITOR_PROBE_SECRET": "probe_fake"}
SECRET_VALUES = tuple(ENV.values()) + ("FIXTURE-PLACEHOLDER-NOT-A-SECRET",)


def load(*names):
    routes = {}
    for name in names:
        data = json.loads((FIXTURES / f"{name}.json").read_text(encoding="utf-8"))
        data.pop("_note", None)
        routes.update(data)
    return routes


class FakeTransport:
    def __init__(self, routes):
        self.routes, self.calls = routes, []

    def __call__(self, host, path, query, headers):
        self.calls.append((host, path, query, headers))
        hit = self.routes.get(f"{host} {path}")
        if hit is None:
            raise AssertionError(f"no fixture for {host} {path}")
        return providers.Response(hit["status"], copy.deepcopy(hit["body"]))


def run(check_id, routes, env=None, baseline=None, transport=None, **ctx_extra):
    fake = transport or FakeTransport(routes)
    ctx = {"offline": False, "baseline": baseline or copy.deepcopy(BASELINE), "trigger": "manual", "deploy_id": None,
           "commit": None, "client": providers.ProviderClient(http=fake, gh=fake), **ctx_extra}
    with mock.patch.dict(os.environ, env if env is not None else ENV, clear=True), \
            mock.patch("shutil.which", return_value="/usr/bin/gh"):
        out = monitor.run_check(monitor.BY_ID[check_id], ctx)
    return out, fake


def body(routes, key):
    return routes[key]["body"]


class ProviderClientTests(unittest.TestCase):
    def setUp(self):
        self.urlopen = mock.patch("urllib.request.OpenerDirector.open",
                                  side_effect=AssertionError("network I/O attempted")).start()
        self.subproc = mock.patch("subprocess.run", side_effect=AssertionError("subprocess attempted")).start()
        self.addCleanup(mock.patch.stopall)

    def test_provider_client_refuses_non_get(self):
        client = providers.ProviderClient()  # real transports: any I/O would hit the patched failures
        for method in ("POST", "PUT", "PATCH", "DELETE", "HEAD", "get"):
            for host, path in (("api.render.com", "/v1/services"), ("api.github.com", f"{REPO}/dependabot/alerts"),
                               ("sandbox-api.paddle.com", "/notification-settings")):
                with self.assertRaises(providers.ProviderRefused, msg=f"{method} {host}"):
                    client.request(method, host, path)
        self.assertEqual(client.calls, [])
        self.urlopen.assert_not_called()
        self.subproc.assert_not_called()

    def test_unlisted_path_refused(self):
        client = providers.ProviderClient()
        refused = (
            ("api.render.com", "/v1/services/srv-dbunbd8jo6nc73akbng0/env-vars"),  # C9: never env values
            ("api.render.com", "/v1/services/srv-dbunbd8jo6nc73akbng0/secret-files"),
            ("api.render.com", "/v1/services/srv-x/../env-vars"),
            ("console.neon.tech", "/api/v2/projects/quiet-cloud-63128335/branches/br-a/roles/maison_app/reveal_password"),
            ("console.neon.tech", "/api/v2/projects/quiet-cloud-63128335/connection_uri"),
            ("api.cloudflare.com", "/client/v4/accounts/abc/r2/buckets"),
            ("api.github.com", f"{REPO}/actions/secrets"),
            ("api.github.com", f"{REPO}/dependabot/alerts?state=open"),
            ("api.github.com", f"{REPO}/branches/.."),  # fix round 1: no "." or ".." segment
            ("api.github.com", f"{REPO}/branches/./protection"),
            ("api.github.com", "/repos/../reo-earnalism-maison/branches/main"),
            ("example.com", "/"),
            ("theearnalism.com", "/api/v1/auth/login"),
        )
        for host, path in refused:
            with self.assertRaises(providers.ProviderRefused, msg=f"{host}{path}"):
                client.get(host, path)
        self.assertEqual(client.calls, [])
        self.urlopen.assert_not_called()
        self.subproc.assert_not_called()

    def test_listed_path_reaches_transport(self):
        fake = FakeTransport(load("render"))
        client = providers.ProviderClient(http=fake, gh=fake)
        resp = client.get("api.render.com", "/v1/services/srv-dbunbd8jo6nc73akbng0")
        self.assertEqual(resp.status, 200)
        self.assertEqual(len(fake.calls), 1)

    def test_refused_request_from_a_check_stops_the_run(self):
        check = monitor.Check("probe.bad", "render", "high", ("api.render.com",), run=lambda c, ctx:
                              providers.ProviderClient().request("DELETE", "api.render.com", "/v1/services"))
        with self.assertRaises(monitor.MonitorError) as caught:
            monitor.run_check(check, {"offline": False})
        self.assertIn("provider write attempted", str(caught.exception))
        self.urlopen.assert_not_called()


class CredentialTests(unittest.TestCase):
    def test_missing_credential_is_not_run(self):
        cases = {"render.deploy": ["MONITOR_RENDER_API_KEY"], "neon.roles": ["MONITOR_NEON_API_KEY",
                 "MONITOR_PROBE_SECRET"], "neon.endpoints": ["MONITOR_NEON_API_KEY"],
                 "cf.zone": ["MONITOR_CLOUDFLARE_TOKEN"], "cost.r2_ops": ["MONITOR_CLOUDFLARE_TOKEN"],
                 "pay.razorpay": ["MONITOR_PROBE_SECRET"], "pay.paddle": ["MONITOR_PROBE_SECRET"]}
        for check_id, names in cases.items():
            out, fake = run(check_id, {}, env={})
            self.assertEqual(out["status"], "not_run", check_id)
            self.assertEqual(out["evidence"]["missing"], names, check_id)
            for name in names:
                self.assertIn(name, out["summary"])
            for host in monitor.BY_ID[check_id].hosts:
                self.assertIn(host, out["summary"], check_id)
            self.assertEqual(fake.calls, [], check_id)

    def test_gh_absent_is_not_run(self):
        with mock.patch("shutil.which", return_value=None):
            out = monitor.run_check(monitor.BY_ID["gh.ci"], {"offline": False})
        self.assertEqual(out["status"], "not_run")

    def test_unreachable_host_is_not_run(self):
        def down(*args):
            raise providers.ProviderUnavailable("api.render.com unreachable (URLError)")
        ctx = {"offline": False, "baseline": BASELINE, "commit": None,
               "client": providers.ProviderClient(http=down, gh=down)}
        with mock.patch.dict(os.environ, ENV, clear=True):
            out = monitor.run_check(monitor.BY_ID["render.deploy"], ctx)
        self.assertEqual(out["status"], "not_run")
        self.assertEqual(out["evidence"]["reason"], "host_unreachable")


class RenderTests(unittest.TestCase):
    def test_render_passes_on_fixture_without_env_values(self):
        out, fake = run("render.deploy", load("render"))
        self.assertEqual(out["status"], "pass", out)
        self.assertFalse(any("env-vars" in path for _, path, _, _ in fake.calls))
        self.assertIs(out["evidence"]["env_values_requested"], False)

    def test_render_autodeploy_on_fails(self):
        routes = load("render")
        body(routes, "api.render.com /v1/services/srv-dbunbd8jo6nc73akbng0")["autoDeploy"] = "yes"
        out, _ = run("render.deploy", routes)
        self.assertEqual(out["status"], "fail")
        self.assertIn("auto-deploy is on", out["summary"])

    def test_render_new_autodeploy_trigger_field(self):
        routes = load("render")
        svc = body(routes, "api.render.com /v1/services/srv-dbunbd8jo6nc73akbng0")
        svc.pop("autoDeploy")
        svc["autoDeployTrigger"] = "commit"
        self.assertEqual(run("render.deploy", routes)[0]["status"], "fail")
        svc["autoDeployTrigger"] = "off"
        self.assertEqual(run("render.deploy", routes)[0]["status"], "pass")

    def test_render_commit_mismatch_and_suspended_fail(self):
        out, _ = run("render.deploy", load("render"), commit="2" * 40)
        self.assertEqual(out["status"], "fail")
        self.assertIn("stated deploy commit", out["summary"])
        routes = load("render")
        body(routes, "api.render.com /v1/services")[1]["service"]["suspended"] = "suspended"
        out, _ = run("render.deploy", routes)
        self.assertIn("suspended services: srv-fakelegacy000000000", out["summary"])

    def test_render_listing_follows_cursor(self):
        # Fix round 1: a suspended service on page 2 of the workspace listing is found.
        routes = load("render")

        class Paged(FakeTransport):
            def __call__(self, host, path, query, headers):
                if path != "/v1/services":
                    return super().__call__(host, path, query, headers)
                self.calls.append((host, path, query, headers))
                if "cursor" not in query:
                    page = [{"service": {"id": f"srv-fake{i:04d}", "suspended": "not_suspended"}, "cursor": f"c{i}"}
                            for i in range(100)]
                else:
                    page = [{"service": {"id": "srv-fakepage2", "suspended": "suspended"}, "cursor": "c100"}]
                return providers.Response(200, page)

        paged = Paged(routes)
        out, _ = run("render.deploy", routes, transport=paged)
        self.assertEqual(out["status"], "fail")
        self.assertIn("suspended services: srv-fakepage2", out["summary"])
        self.assertEqual(out["evidence"]["services_listed"], 101)
        listing = [c[2] for c in paged.calls if c[1] == "/v1/services"]
        self.assertEqual(listing, [{"limit": 100}, {"limit": 100, "cursor": "c99"}])

    def test_render_listing_is_bounded(self):
        routes = load("render")

        class Endless(FakeTransport):
            def __call__(self, host, path, query, headers):
                if path != "/v1/services":
                    return super().__call__(host, path, query, headers)
                self.calls.append((host, path, query, headers))
                return providers.Response(200, [{"service": {"id": "srv-x"}, "cursor": "again"}] * 100)

        endless = Endless(routes)
        out, _ = run("render.deploy", routes, transport=endless)
        self.assertEqual(out["status"], "error")
        self.assertEqual(sum(1 for c in endless.calls if c[1] == "/v1/services"), 10)

    def test_render_latest_deploy_not_live_fails(self):
        routes = load("render")
        body(routes, "api.render.com /v1/services/srv-dbunbd8jo6nc73akbng0/deploys")[0]["deploy"]["status"] = "build_failed"
        self.assertEqual(run("render.deploy", routes)[0]["status"], "fail")


class NeonTests(unittest.TestCase):
    def routes(self):
        return load("neon", "summary")

    def test_neon_roles_pass_on_fixture(self):
        out, _ = run("neon.roles", self.routes())
        self.assertEqual(out["status"], "pass", out)

    def test_neon_owner_runtime_role_fails(self):
        routes = self.routes()
        dbs = body(routes, "console.neon.tech /api/v2/projects/quiet-cloud-63128335/branches/br-fake-main-000001/databases")
        dbs["databases"][0]["owner_name"] = "maison_app"
        out, _ = run("neon.roles", routes)
        self.assertEqual(out["status"], "fail")
        self.assertIn("runtime role maison_app owns database neondb", out["summary"])
        routes = self.routes()
        body(routes, "theearnalism.com /api/v1/health/security")["runtime_role_is_owner"] = True
        out, _ = run("neon.roles", routes)
        self.assertEqual(out["status"], "fail")
        self.assertIn("runtime_role_is_owner=True", out["summary"])

    def test_neon_superuser_attributes_fail(self):
        # S30: a console-created role may be a neon_superuser member; that and the role attributes fail.
        for attr in providers.RUNTIME_ROLE_FLAGS:
            routes = self.routes()
            body(routes, "theearnalism.com /api/v1/health/security")["runtime_role"] = {attr: True}
            out, _ = run("neon.roles", routes)
            self.assertEqual(out["status"], "fail", attr)
            self.assertIn(attr, out["summary"])

    def test_neon_unexpected_role_and_missing_summary_answer_fail(self):
        routes = self.routes()
        body(routes, "console.neon.tech /api/v2/projects/quiet-cloud-63128335/branches/br-fake-main-000001/roles")[
            "roles"].append({"name": "console_admin"})
        out, _ = run("neon.roles", routes)
        self.assertIn("unexpected roles: console_admin", out["summary"])
        routes = self.routes()
        del body(routes, "theearnalism.com /api/v1/health/security")["runtime_role_is_owner"]
        self.assertEqual(run("neon.roles", routes)[0]["status"], "fail")

    def test_neon_region_unavailable_is_not_run(self):
        routes = self.routes()
        routes["theearnalism.com /api/v1/health/security"] = {"status": 403, "body": {
            "code": "service_region_unavailable"}}
        out, _ = run("neon.roles", routes)
        self.assertEqual(out["status"], "not_run")
        self.assertEqual(out["evidence"]["reason"], "probe_region_unavailable")

    def test_neon_ip_allow_on_launch_is_not_available_on_plan(self):
        out, _ = run("neon.endpoints", self.routes())
        self.assertEqual(out["status"], "pass", out)
        self.assertEqual(out["evidence"]["ip_allow"], "not_available_on_plan")
        self.assertEqual(out["evidence"]["protected_branches"], "not_available_on_plan")

    def test_neon_branch_with_compute_and_pooler_off_fail(self):
        routes = self.routes()
        key = "console.neon.tech /api/v2/projects/quiet-cloud-63128335/endpoints"
        body(routes, key)["endpoints"].append({"id": "ep-fake-2", "branch_id": "br-fake-rehearsal", "type": "read_write"})
        out, _ = run("neon.endpoints", routes)
        self.assertEqual(out["status"], "fail")
        self.assertIn("branches with compute besides the default", out["summary"])
        routes = self.routes()
        body(routes, key)["endpoints"][0].update(pooler_enabled=False, pooler_mode="session")
        self.assertIn("pooler is off", run("neon.endpoints", routes)[0]["summary"])


class CloudflareTests(unittest.TestCase):
    def test_cf_zone_pass_never_keeps_header_value(self):
        out, _ = run("cf.zone", load("cloudflare"))
        self.assertEqual(out["status"], "pass", out)
        self.assertEqual(out["evidence"]["cache_rules_baseline"], "unrecorded")
        self.assertNotIn("FIXTURE-PLACEHOLDER", json.dumps(out))

    def test_cf_zone_ssl_and_missing_transform_fail(self):
        routes = load("cloudflare")
        zone = "0123456789abcdef0123456789abcdef"
        body(routes, f"api.cloudflare.com /client/v4/zones/{zone}/settings/ssl")["result"]["value"] = "full"
        routes[f"api.cloudflare.com /client/v4/zones/{zone}/rulesets/phases/http_request_late_transform/entrypoint"] = {
            "status": 404, "body": {"success": False, "errors": [{"code": 10003}]}}
        out, _ = run("cf.zone", routes)
        self.assertEqual(out["status"], "fail")
        self.assertIn("SSL mode is full", out["summary"])
        self.assertIn("no enabled transform rule sets x-maison-origin", out["summary"])

    def test_r2_ops_above_70_percent_warns(self):
        routes = load("cloudflare")
        groups = body(routes, "api.cloudflare.com /client/v4/graphql")["data"]["viewer"]["accounts"][0][
            "r2OperationsAdaptiveGroups"]
        groups[0]["sum"]["requests"] = 6_800_000  # + 300,000 = 7.1 M of 10 M
        out, fake = run("cost.r2_ops", routes, now=_dt.datetime(2026, 11, 29, 12, tzinfo=_dt.timezone.utc))
        self.assertEqual(out["status"], "fail")
        self.assertEqual(out["evidence"]["level"], "warn")
        self.assertEqual(out["evidence"]["class_b_requests"], 7_100_000)
        self.assertIn("no spending without the owner's word", out["summary"])
        graphql = [c for c in fake.calls if c[1] == "/client/v4/graphql"][0]
        self.assertEqual(json.loads(graphql[2]["variables"])["start"], "2026-11-01T00:00:00Z")

    def test_r2_ops_unexpected_shapes_are_error(self):
        # Fix round 1: null data, no account, or no operations field must never read as 0 usage.
        key = "api.cloudflare.com /client/v4/graphql"
        shapes = {"null data": {"errors": None, "data": None},
                  "no account": {"errors": None, "data": {"viewer": {"accounts": []}}},
                  "no groups field": {"errors": None, "data": {"viewer": {"accounts": [{}]}}}}
        for name, shape in shapes.items():
            routes = load("cloudflare")
            routes[key] = {"status": 200, "body": shape}
            out, _ = run("cost.r2_ops", routes)
            self.assertEqual(out["status"], "error", name)

    def test_cloudflare_missing_success_field_is_error(self):
        routes = load("cloudflare")
        zone = "0123456789abcdef0123456789abcdef"
        del body(routes, f"api.cloudflare.com /client/v4/zones/{zone}/settings/ssl")["success"]
        self.assertEqual(run("cf.zone", routes)[0]["status"], "error")

    def test_r2_ops_under_threshold_passes(self):
        out, _ = run("cost.r2_ops", load("cloudflare"))
        self.assertEqual(out["status"], "pass", out)
        self.assertEqual(out["evidence"]["fraction"], 0.15)


def paddle_on():
    base = copy.deepcopy(BASELINE)
    base["summary_expected"]["paddle"]["enabled"] = True
    return base


def paddle_routes(enabled):
    routes = load("paddle", "summary")
    body(routes, "theearnalism.com /api/v1/health/security")["paddle"]["enabled"] = enabled
    return routes


class PaddleStateTests(unittest.TestCase):
    """Root ruling (E3 fix round 1): while the baseline says Paddle is off, pay.paddle measures the app state."""

    def test_paddle_disabled_as_expected_passes_without_paddle_key(self):
        env = {"MONITOR_PROBE_SECRET": "probe_fake"}
        out, fake = run("pay.paddle", load("summary"), env=env)
        self.assertEqual(out["status"], "pass", out)
        self.assertEqual(out["summary"], "Paddle disabled as expected")
        self.assertEqual([c[0] for c in fake.calls], ["theearnalism.com"])

    def test_paddle_enabled_while_baseline_off_fails(self):
        out, fake = run("pay.paddle", paddle_routes(True))
        self.assertEqual(out["status"], "fail")
        self.assertEqual(out["severity"], "high")
        self.assertIn("enabled in the app while the baseline says it is off", out["summary"])
        self.assertNotIn("sandbox-api.paddle.com", [c[0] for c in fake.calls])

    def test_paddle_missing_from_summary_fails(self):
        routes = load("summary")
        del body(routes, "theearnalism.com /api/v1/health/security")["paddle"]
        self.assertEqual(run("pay.paddle", routes)[0]["status"], "fail")

    def test_paddle_missing_probe_secret_is_not_run(self):
        out, fake = run("pay.paddle", load("summary"), env={"MONITOR_PADDLE_API_KEY": "pdl_sdbx_apikey_fake"})
        self.assertEqual(out["status"], "not_run")
        self.assertEqual(out["evidence"]["missing"], ["MONITOR_PROBE_SECRET"])
        self.assertEqual(fake.calls, [])

    def test_paddle_on_without_api_key_is_not_run(self):
        out, fake = run("pay.paddle", paddle_routes(True), env={"MONITOR_PROBE_SECRET": "probe_fake"},
                        baseline=paddle_on())
        self.assertEqual(out["status"], "not_run")
        self.assertEqual(out["evidence"]["missing"], ["MONITOR_PADDLE_API_KEY"])
        self.assertIn("api.paddle.com", out["summary"])
        self.assertEqual([c[0] for c in fake.calls], ["theearnalism.com"])

    def test_paddle_on_but_app_disabled_fails(self):
        out, _ = run("pay.paddle", paddle_routes(False), baseline=paddle_on())
        self.assertEqual(out["status"], "fail")
        self.assertIn("disabled in the app while the baseline says it is on", out["summary"])


class PaymentTests(unittest.TestCase):
    def test_paddle_pass_never_keeps_endpoint_secret(self):
        out, fake = run("pay.paddle", paddle_routes(True), baseline=paddle_on())
        self.assertEqual(out["status"], "pass", out)
        self.assertEqual([c[0] for c in fake.calls], ["theearnalism.com", "sandbox-api.paddle.com"])
        self.assertNotIn("FIXTURE-PLACEHOLDER", json.dumps(out))

    def test_paddle_webhook_destination_mismatch_fails(self):
        routes = paddle_routes(True)
        body(routes, "sandbox-api.paddle.com /notification-settings")["data"][0]["destination"] = \
            "https://attacker.example/hook"
        out, _ = run("pay.paddle", routes, baseline=paddle_on())
        self.assertEqual(out["status"], "fail")
        self.assertIn("0 active notification destinations", out["summary"])
        self.assertIn("other active notification destinations: https://attacker.example/hook", out["summary"])

    def test_paddle_unexpected_event_and_live_key_fail(self):
        routes = paddle_routes(True)
        body(routes, "sandbox-api.paddle.com /notification-settings")["data"][0]["subscribed_events"].append(
            {"name": "customer.created"})
        self.assertIn("unexpected events: customer.created",
                      run("pay.paddle", routes, baseline=paddle_on())[0]["summary"])
        out, fake = run("pay.paddle", paddle_routes(True), baseline=paddle_on(),
                        env={**ENV, "MONITOR_PADDLE_API_KEY": "pdl_live_apikey_fake"})
        self.assertEqual(out["status"], "fail")
        self.assertNotIn("sandbox-api.paddle.com", [c[0] for c in fake.calls])
        self.assertNotIn("api.paddle.com", [c[0] for c in fake.calls])

    def test_razorpay_mode_from_summary(self):
        out, _ = run("pay.razorpay", load("summary"))
        self.assertEqual(out["status"], "pass", out)
        routes = load("summary")
        body(routes, "theearnalism.com /api/v1/health/security")["razorpay"] = {"enabled": True, "mode": "live",
                                                                                "key_prefix_class": "live"}
        out, _ = run("pay.razorpay", routes)
        self.assertEqual(out["status"], "fail")
        self.assertIn("mode is live", out["summary"])

    def test_razorpay_key_prefix_class(self):
        # E2: the class of the key id prefix only; a live key while not live-approved fails, unset passes when off.
        for klass, status in (("test", "pass"), ("unset", "pass"), ("live", "fail"), ("other", "fail")):
            routes = load("summary")
            body(routes, "theearnalism.com /api/v1/health/security")["razorpay"]["key_prefix_class"] = klass
            self.assertEqual(run("pay.razorpay", routes)[0]["status"], status, klass)
        routes = load("summary")
        del body(routes, "theearnalism.com /api/v1/health/security")["razorpay"]["key_prefix_class"]
        self.assertEqual(run("pay.razorpay", routes)[0]["status"], "fail")
        routes = load("summary")
        body(routes, "theearnalism.com /api/v1/health/security")["razorpay"].update(enabled=True, key_prefix_class="unset")
        self.assertEqual(run("pay.razorpay", routes)[0]["status"], "fail")

    def test_wrong_probe_secret_is_error_not_pass(self):
        routes = {"theearnalism.com /api/v1/health/security": {"status": 401, "body": {"code": "unauthorized"}}}
        self.assertEqual(run("pay.razorpay", routes)[0]["status"], "error")


class GitHubTests(unittest.TestCase):
    def test_github_pass_on_fixture(self):
        for check_id in ("gh.ci", "gh.alerts", "gh.branch"):
            out, _ = run(check_id, load("github"))
            self.assertEqual(out["status"], "pass", out)
        out, _ = run("gh.alerts", load("github"))
        self.assertEqual(out["evidence"]["code_scanning"], "not_enabled")
        self.assertEqual(out["evidence"]["secret_scanning"], "not_enabled")

    def test_dependabot_high_alert_fails(self):
        routes = load("github")
        routes[f"api.github.com {REPO}/dependabot/alerts"]["body"] = [
            {"number": 7, "state": "open", "dependency": {"package": {"name": "django"}},
             "security_advisory": {"severity": "high", "ghsa_id": "GHSA-fake-fake-fake"}}]
        out, fake = run("gh.alerts", routes)
        self.assertEqual(out["status"], "fail")
        self.assertIn("django GHSA-fake-fake-fake", out["summary"])
        self.assertEqual(fake.calls[0][2]["state"], "open")

    def test_secret_scanning_alert_never_keeps_secret(self):
        routes = load("github")
        routes[f"api.github.com {REPO}/secret-scanning/alerts"] = {"status": 200, "body": [
            {"number": 1, "state": "open", "secret_type": "fake_token", "secret": "FIXTURE-PLACEHOLDER-NOT-A-SECRET"}]}
        out, _ = run("gh.alerts", routes)
        self.assertEqual(out["status"], "fail")
        self.assertNotIn("FIXTURE-PLACEHOLDER", json.dumps(out))

    def test_ci_failure_and_unprotected_branch_fail(self):
        routes = load("github")
        routes[f"api.github.com {REPO}/actions/workflows/checks.yml/runs"]["body"]["workflow_runs"][0][
            "conclusion"] = "failure"
        self.assertEqual(run("gh.ci", routes)[0]["status"], "fail")
        routes[f"api.github.com {REPO}/branches/main/protection"] = {"status": 404, "body": {
            "message": "Branch not protected"}}
        out, _ = run("gh.branch", routes)
        self.assertEqual(out["status"], "fail")
        self.assertIn("does not require the postgres-acceptance check", out["summary"])


class RedactionTests(unittest.TestCase):
    def test_no_credential_value_in_any_result(self):
        routes = load("render", "neon", "summary", "cloudflare", "paddle", "github")
        for check_id in providers.RUNNERS:
            out, _ = run(check_id, routes)
            text = json.dumps(out)
            for value in SECRET_VALUES:
                self.assertNotIn(value, text, check_id)


if __name__ == "__main__":
    unittest.main()
