"""POST /api/v1/funnel/events: same-origin, cookie-free, consent-respecting daily counting."""
import io
import json
import tempfile
from datetime import date
from types import SimpleNamespace
from unittest import mock

from django.core.management import call_command
from django.test import Client, TestCase, override_settings
from django.urls import resolve

from core.models import FunnelDailyCount
from library.models import Edition

EN = "20000000-0000-4000-8000-000000000001"
BN = "20000000-0000-4000-8000-000000000002"
URL = "/api/v1/funnel/events"
SAME = {"HTTP_ORIGIN": "http://testserver"}


def body(*rows):
    return json.dumps({"events": list(rows)})


VIEW = {"event": "title_viewed", "title": EN}
LIMITER_INSTANT = 1795000900.25  # 40.25 s after a minute starts (1795000860 is a multiple of 60)
HELD_DAY = date(2026, 11, 18)  # a fixed day for the view to read as today


class FunnelEndpointTests(TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory(); self.addCleanup(directory.cleanup)
        override = override_settings(MEDIA_ROOT=directory.name, MAISON_LOCAL_FIXTURES=True, LOCAL=True, PUBLIC_BASE_URL="https://theearnalism.com",
                                     MAISON_FUNNEL_PAUSED_TERRITORIES=())
        override.enable(); self.addCleanup(override.disable)
        call_command("seed_local_pilot", stdout=io.StringIO())

    def post(self, payload, content_type="application/json", **extra):
        headers = {**SAME, **extra}
        return self.client.post(URL, payload, content_type=content_type, **headers)

    def total(self, event=None):
        rows = FunnelDailyCount.objects.all()
        if event:
            rows = rows.filter(event=event)
        return sum(r.count for r in rows)

    def test_route_resolves(self):
        self.assertEqual(resolve(URL).route, "api/v1/funnel/events")

    def test_json_batch_increments_daily_counter(self):
        # The view stamps the row with date.today() when it serves the request. Reading date.today() again here
        # fails if midnight passes between the two reads, so the day the view reads is held at a fixed one.
        with mock.patch("core.views.date", SimpleNamespace(today=lambda: HELD_DAY)):
            r = self.post(body(VIEW, VIEW))
        self.assertEqual(r.status_code, 204)
        row = FunnelDailyCount.objects.get(event="title_viewed")
        self.assertEqual((row.count, row.region, row.day, str(row.title)), (2, "IN", HELD_DAY, EN))

    def test_beacon_text_plain_counts_once(self):
        self.assertEqual(self.post(body(VIEW), content_type="text/plain;charset=UTF-8").status_code, 204)
        self.assertEqual(self.total(), 1)

    def test_cross_origin_rejected_403(self):
        r = self.client.post(URL, body(VIEW), content_type="application/json", HTTP_ORIGIN="https://evil.example")
        self.assertEqual(r.status_code, 403)
        self.assertEqual(self.total(), 0)

    def test_matching_origin_is_not_enough_when_the_browser_says_cross_site(self):
        # Browsers send Sec-Fetch-Site themselves and scripts cannot set it, so a page on a sibling or other site
        # that reaches this endpoint is refused even though the Origin value looks right.
        for site in ("cross-site", "same-site", "none"):
            with self.subTest(site=site):
                r = self.post(body(VIEW), HTTP_SEC_FETCH_SITE=site)
                self.assertEqual(r.status_code, 403)
        self.assertEqual(self.total(), 0)

    def test_matching_origin_with_same_origin_fetch_site_accepted(self):
        self.assertEqual(self.post(body(VIEW), HTTP_SEC_FETCH_SITE="same-origin").status_code, 204)

    def test_missing_origin_with_sec_fetch_same_origin_accepted(self):
        r = self.client.post(URL, body(VIEW), content_type="application/json", HTTP_SEC_FETCH_SITE="same-origin")
        self.assertEqual(r.status_code, 204)

    def test_missing_origin_and_fetch_site_rejected(self):
        r = self.client.post(URL, body(VIEW), content_type="application/json")
        self.assertEqual(r.status_code, 403)
        self.assertEqual(self.total(), 0)

    def test_unsupported_content_type_415(self):
        self.assertEqual(self.post(body(VIEW), content_type="application/x-www-form-urlencoded").status_code, 415)

    def test_body_over_4096_bytes_413(self):
        self.assertEqual(self.post(" " * 4097 + body(VIEW)).status_code, 413)
        self.assertEqual(self.total(), 0)

    def test_malformed_json_400(self):
        self.assertEqual(self.post("{nope").status_code, 400)

    def test_invalid_event_422(self):
        self.assertEqual(self.post(body({"event": "bogus", "title": EN})).status_code, 422)

    def test_mixed_batch_counts_nothing(self):
        r = self.post(body(VIEW, {"event": "bogus", "title": EN}))
        self.assertEqual(r.status_code, 422)
        self.assertEqual(self.total(), 0)

    def test_gpc_header_counts_nothing_204(self):
        self.assertEqual(self.post(body(VIEW), HTTP_SEC_GPC="1").status_code, 204)
        self.assertEqual(self.total(), 0)

    def test_dnt_header_counts_nothing_204(self):
        self.assertEqual(self.post(body(VIEW), HTTP_DNT="1").status_code, 204)
        self.assertEqual(self.total(), 0)

    def test_paused_region_counts_nothing_204(self):
        with override_settings(MAISON_FUNNEL_PAUSED_TERRITORIES=("IN",)):
            self.assertEqual(self.post(body(VIEW)).status_code, 204)
        self.assertEqual(self.total(), 0)

    def test_unlisted_territory_counted_as_zz(self):
        with override_settings(MAISON_SERVICE_TERRITORIES=("US",)):
            self.assertEqual(self.post(body(VIEW)).status_code, 204)
        self.assertEqual(FunnelDailyCount.objects.get().region, "ZZ")

    def test_unpublished_title_dropped_rest_counted(self):
        Edition.objects.filter(pk=BN).update(live_revision=None)
        r = self.post(body(VIEW, {"event": "title_viewed", "title": BN}))
        self.assertEqual(r.status_code, 204)
        self.assertEqual(list(FunnelDailyCount.objects.values_list("title", flat=True)), [__import__("uuid").UUID(EN)])

    def test_unknown_title_dropped(self):
        r = self.post(body({"event": "title_viewed", "title": "30000000-0000-4000-8000-0000000000aa"}))
        self.assertEqual(r.status_code, 204)
        self.assertEqual(self.total(), 0)

    def test_61st_request_in_window_is_429_with_retry_after(self):
        # The limiter counts in fixed wall-clock windows (accounts.services.check_rate: int(time.time()) // 60 for
        # this policy). Sixty-one real-time requests that straddle hh:mm:00 are split over two counters and the 61st
        # is let through (CI, 16 Dec 2026: 204 != 429 at 10:30:00 UTC). Hold the clock the limiter reads at one
        # instant, 40.25 s into a minute, for all 61 requests. Only the limiter's clock is held: the row's
        # expires_at and the counter's day still come from the real clock and do not decide the count.
        with mock.patch("accounts.services.time", SimpleNamespace(time=lambda: LIMITER_INSTANT)):
            for _ in range(60):
                self.assertEqual(self.post(body(VIEW)).status_code, 204)
            r = self.post(body(VIEW))
        self.assertEqual(r.status_code, 429)
        # 20 s is what is left of the held minute, so this also fails if the limiter stops reading the held clock.
        self.assertEqual(r["Retry-After"], "20")
        self.assertEqual(self.total(), 60)

    def test_response_has_no_set_cookie_and_session_untouched(self):
        r = self.post(body(VIEW))
        self.assertNotIn("Set-Cookie", r)
        self.assertEqual(len(r.cookies), 0)
        self.assertNotIn("sessionid", self.client.cookies)

    def test_get_is_405(self):
        self.assertEqual(self.client.get(URL).status_code, 405)


class AuthCompletedTests(TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory(); self.addCleanup(directory.cleanup)
        override = override_settings(MEDIA_ROOT=directory.name, MAISON_LOCAL_FIXTURES=True, LOCAL=True, PUBLIC_BASE_URL="https://theearnalism.com",
                                     MAISON_FUNNEL_PAUSED_TERRITORIES=())
        override.enable(); self.addCleanup(override.disable)
        call_command("seed_local_pilot", stdout=io.StringIO())
        from accounts.models import User
        self.user = User.objects.create_user(email="a@example.com", password="correct horse battery 9")

    def login(self, return_to=None, **extra):
        from django.contrib.auth.signals import user_logged_in
        from django.test import RequestFactory
        data = {"return_to": return_to} if return_to else {}
        request = RequestFactory().post("/en/sign-in/", data, **extra)
        request.territory = "IN"
        request.session = self.client.session
        user_logged_in.send(sender=type(self.user), request=request, user=self.user)

    def test_title_and_format_come_from_return_path(self):
        self.login(f"/en/read/{EN}/")
        row = FunnelDailyCount.objects.get(event="auth_completed")
        self.assertEqual((str(row.title), row.format, row.count), (EN, "read", 1))

    def test_no_return_path_counts_untitled(self):
        self.login()
        row = FunnelDailyCount.objects.get(event="auth_completed")
        self.assertEqual((row.title, row.format), (None, ""))

    def test_staff_and_superuser_sign_ins_are_not_counted(self):
        from accounts.models import User
        for flag in ("is_staff", "is_superuser"):
            User.objects.filter(pk=self.user.pk).update(**{flag: True})
            self.user.refresh_from_db()
            self.login()
            User.objects.filter(pk=self.user.pk).update(**{flag: False})
            self.user.refresh_from_db()
        self.assertEqual(FunnelDailyCount.objects.count(), 0)

    def test_member_sign_in_is_still_counted(self):
        self.login()
        self.assertEqual(FunnelDailyCount.objects.get(event="auth_completed").count, 1)

    def test_gpc_counts_nothing_and_login_still_succeeds(self):
        self.login(f"/en/read/{EN}/", HTTP_SEC_GPC="1")
        self.assertEqual(FunnelDailyCount.objects.count(), 0)

    def test_counter_failure_never_blocks_sign_in(self):
        from unittest import mock
        with mock.patch("core.funnel.record", side_effect=RuntimeError("down")):
            self.login(f"/en/read/{EN}/")


class BeaconIgnoresCookiesTests(TestCase):
    """A signed-in browser's beacon must not read or change its session (spec: no cookie in, no cookie out)."""

    def test_signed_in_member_with_a_missing_device_cookie_is_not_logged_out_by_the_beacon(self):
        from django.conf import settings
        from accounts.models import User
        from accounts.test_security_p1 import CHOICE
        User.objects.create_user("b@example.com", "Regression-Password-Choice-47", is_verified=True)
        client = Client(enforce_csrf_checks=True, REMOTE_ADDR="192.0.2.88")
        csrf = client.get("/api/v1/session").json()["csrf_token"]
        r = client.post("/api/v1/auth/login", json.dumps({"email": "b@example.com", "password": "Regression-Password-Choice-47", **CHOICE}),
                        content_type="application/json", HTTP_X_CSRFTOKEN=csrf)
        self.assertEqual(r.status_code, 200)
        client.cookies.pop(getattr(settings, "DEVICE_COOKIE_NAME", "__Host-earnalism_device"), None)
        r = client.post(URL, body(VIEW), content_type="text/plain", **SAME)
        self.assertEqual(r.status_code, 204)
        self.assertEqual(len(r.cookies), 0, dict(r.cookies))
        self.assertNotIn("Set-Cookie", r)
