"""Funnel journey: title page declares its event, the beacon counts it, sign-in from that title counts auth_completed,
the reader page declares its event, and each step is counted once with no identifier. Django test client on PostgreSQL."""
import io
import json
import re
import tempfile

from django.conf import settings
from django.core.management import call_command
from django.test import Client, TestCase, override_settings

from accounts.test_security_p1 import CHOICE
from core.models import FunnelDailyCount

EN = "20000000-0000-4000-8000-000000000001"
UNIT = "40000000-0000-4000-8000-000000000001"
PASSWORD = "Regression-Password-Choice-47"
PAGE = re.compile(r'<script id="funnel-page" type="application/json">(.*?)</script>', re.S)


@override_settings(MAISON_FUNNEL_PAUSED_TERRITORIES=())
class FunnelFlowTests(TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory(); self.addCleanup(directory.cleanup)
        override = override_settings(MEDIA_ROOT=directory.name, MAISON_LOCAL_FIXTURES=True, LOCAL=True)
        override.enable(); self.addCleanup(override.disable)
        call_command("seed_local_pilot", stdout=io.StringIO())
        from accounts.models import User
        User.objects.create_user("flow@example.com", PASSWORD, is_verified=True)
        self.client = Client(enforce_csrf_checks=True, REMOTE_ADDR="192.0.2.56")

    def beacon(self, events):
        r = self.client.post("/api/v1/funnel/events", json.dumps({"events": events}), content_type="text/plain", HTTP_ORIGIN="http://testserver")
        self.assertEqual(r.status_code, 204)

    def counts(self):
        return {(r.event, r.format): r.count for r in FunnelDailyCount.objects.all()}

    def test_title_to_sign_in_to_reader_journey_counts_each_step_once(self):
        html = self.client.get(f"/en/titles/{EN}/").content.decode()
        declared = json.loads(PAGE.search(html).group(1))["events"]
        self.assertEqual(declared, [{"event": "title_viewed", "title": EN}])
        self.beacon(declared)
        self.client.get("/en/sign-in/")
        r = self.client.post("/en/sign-in/", {"email": "flow@example.com", "password": PASSWORD, "return_to": f"/en/read/{EN}/{UNIT}/",
                                              "csrfmiddlewaretoken": self.client.cookies[settings.CSRF_COOKIE_NAME].value, **CHOICE})
        self.assertEqual(r.status_code, 302, r.content[:300])
        html = self.client.get(f"/en/read/{EN}/{UNIT}/").content.decode()
        reader = json.loads(PAGE.search(html).group(1))["events"]
        self.assertEqual(len(reader), 1)
        self.beacon(reader + [{"event": "chapter_finished", "title": EN, "format": "read"}])
        self.beacon(reader)  # a second beacon for the same page view adds to the daily total (client dedupes per page view)
        got = self.counts()
        self.assertEqual(got[("title_viewed", "")], 1)
        self.assertEqual(got[("auth_completed", "read")], 1)
        self.assertEqual(got[("chapter_finished", "read")], 1)
        self.assertEqual({f.name for f in FunnelDailyCount._meta.get_fields()}, {"id", "day", "event", "title", "format", "region", "count"})
