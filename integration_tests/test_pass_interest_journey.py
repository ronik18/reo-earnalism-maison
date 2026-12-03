"""Journey: sign in, see the Pass question, answer it, reload and see the saved choice; Free and the struck prices
stay; the funnel counters hold no identifier. Django test client on PostgreSQL (no browser; the browser path is the
client unit tests plus the web page tests)."""
import io
import json
import tempfile

from django.conf import settings
from django.core.management import call_command
from django.test import Client, TestCase, override_settings

from accounts.test_security_p1 import CHOICE
from core.models import FunnelDailyCount, PassInterest

PASSWORD = "Regression-Password-Choice-47"


@override_settings(FREE_ACCESS_ENABLED=True, MAISON_FUNNEL_PAUSED_TERRITORIES=())
class PassInterestJourneyTests(TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory(); self.addCleanup(directory.cleanup)
        override = override_settings(MEDIA_ROOT=directory.name, MAISON_LOCAL_FIXTURES=True, LOCAL=True)
        override.enable(); self.addCleanup(override.disable)
        call_command("seed_local_pilot", stdout=io.StringIO())
        from accounts.models import User
        User.objects.create_user("journey@example.com", PASSWORD, is_verified=True)
        self.client = Client(enforce_csrf_checks=True, REMOTE_ADDR="192.0.2.55")
        self.csrf = self.client.get("/api/v1/session").json()["csrf_token"]

    def send(self, method, path, data):
        return getattr(self.client, method)(path, json.dumps(data), content_type="application/json", HTTP_X_CSRFTOKEN=self.csrf,
                                            HTTP_ORIGIN="http://testserver")

    def test_answer_then_reload_shows_saved_choice_and_free_price(self):
        r = self.send("post", "/api/v1/auth/login", {"email": "journey@example.com", "password": PASSWORD, **CHOICE})
        self.assertEqual(r.status_code, 200, r.content)
        self.csrf = r.json()["csrf_token"]
        html = self.client.get("/en/pass/").content.decode()
        self.assertIn('id="pass-interest"', html)
        self.assertNotIn(" checked", html.split('id="pass-interest"', 1)[1].split("</form>", 1)[0])
        self.assertEqual(self.send("put", "/api/v1/me/pass-interest", {"choice": "parts", "notify": True}).status_code, 204)
        html = self.client.get("/en/pass/").content.decode()
        form = html.split('id="pass-interest"', 1)[1].split("</form>", 1)[0]
        self.assertRegex(form, r'value="parts"\s+checked')
        self.assertRegex(form, r'name="notify"\s+checked')
        self.assertIn("<s>₹99</s>", html)
        self.assertIn("<s>₹999</s>", html)
        self.assertEqual(PassInterest.objects.count(), 1)

    def test_prompt_events_are_counted_without_any_identifier(self):
        body = json.dumps({"events": [{"event": "pass_prompt_shown", "format": "listen"}]})
        r = self.client.post("/api/v1/funnel/events", body, content_type="text/plain", HTTP_ORIGIN="http://testserver")
        self.assertEqual(r.status_code, 204)
        row = FunnelDailyCount.objects.get(event="pass_prompt_shown")
        self.assertEqual((row.title, row.format, row.count), (None, "listen", 1))
        self.assertEqual({f.name for f in FunnelDailyCount._meta.get_fields()}, {"id", "day", "event", "title", "format", "region", "count"})
