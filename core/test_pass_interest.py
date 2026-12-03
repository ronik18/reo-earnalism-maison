"""Member-only Pass-interest answer: one row per member, deleted and exported with the account."""
import json
import uuid

from django.conf import settings
from django.test import Client, TestCase

from accounts.models import User
from core.funnel import validate_batch
from core.models import FunnelDailyCount, PassInterest

PASS = "Regression-Password-Choice-47"
URL = "/api/v1/me/pass-interest"


class PassInterestApiTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user("m@example.com", PASS, is_verified=True)
        from accounts.test_security_p1 import CHOICE
        self.client = Client(enforce_csrf_checks=True, REMOTE_ADDR="192.0.2.77")
        self.csrf = self.client.get("/api/v1/session").json()["csrf_token"]
        r = self.client.post("/api/v1/auth/login", {"email": "m@example.com", "password": PASS, **CHOICE},
                             content_type="application/json", HTTP_X_CSRFTOKEN=self.csrf)
        self.assertEqual(r.status_code, 200, r.content)
        self.csrf = r.json()["csrf_token"]

    def put(self, payload):
        return self.client.put(URL, json.dumps(payload), content_type="application/json", HTTP_X_CSRFTOKEN=self.csrf)

    def test_put_creates_then_updates(self):
        self.assertEqual(self.put({"choice": "audio", "notify": True}).status_code, 204)
        row = PassInterest.objects.get(user=self.user)
        self.assertEqual((row.choice, row.notify), ("audio", True))
        self.assertEqual(self.put({"choice": "both", "notify": False}).status_code, 204)
        row.refresh_from_db()
        self.assertEqual((row.choice, row.notify), ("both", False))

    def test_second_submit_updates_not_duplicates(self):
        self.put({"choice": "audio", "notify": False})
        self.put({"choice": "neither", "notify": True})
        self.assertEqual(PassInterest.objects.filter(user=self.user).count(), 1)
        self.assertEqual(PassInterest.objects.get(user=self.user).choice, "neither")

    def test_anonymous_is_refused(self):
        anon = Client(enforce_csrf_checks=False)
        r = anon.put(URL, json.dumps({"choice": "audio", "notify": False}), content_type="application/json")
        self.assertEqual(r.status_code, 401)
        self.assertEqual(PassInterest.objects.count(), 0)

    def test_unknown_choice_is_refused(self):
        self.assertIn(self.put({"choice": "free-forever", "notify": False}).status_code, (400, 422))
        self.assertEqual(PassInterest.objects.count(), 0)

    def test_notify_must_be_boolean_and_no_extra_fields(self):
        self.assertIn(self.put({"choice": "audio", "notify": "yes"}).status_code, (400, 422))
        self.assertIn(self.put({"choice": "audio", "notify": True, "email": "x@y.z"}).status_code, (400, 422))

    def test_account_deletion_removes_pass_interest(self):
        """Runs the real deletion job, not a read of its source."""
        from django.utils import timezone
        from accounts.privacy import delete_account
        from core.models import OutboxJob
        PassInterest.objects.create(user=self.user, choice="audio", notify=True)
        other = User.objects.create_user("other@example.com", PASS, is_verified=True)
        PassInterest.objects.create(user=other, choice="both", notify=False)
        job = OutboxJob.objects.create(kind="privacy_delete", actor=self.user, dedupe_key=uuid.uuid4().hex, payload={},
                                       not_before=timezone.now())
        self.assertEqual(delete_account(job)["status"], "anonymised")
        self.assertFalse(PassInterest.objects.filter(user=self.user).exists())
        self.assertTrue(PassInterest.objects.filter(user=other).exists())

    def test_export_includes_pass_interest(self):
        """Runs the real export writer and reads the file back."""
        import tempfile
        import time
        from accounts.privacy import _write_export
        PassInterest.objects.create(user=self.user, choice="parts", notify=True)
        other = User.objects.create_user("other@example.com", PASS, is_verified=True)
        PassInterest.objects.create(user=other, choice="neither", notify=False)
        with tempfile.TemporaryFile() as handle:
            _write_export(self.user, handle, time.monotonic() + 30)
            exported = json.loads(handle.read())
        self.assertEqual([(r["choice"], r["notify"]) for r in exported["pass_interest"]], [("parts", True)])


class PassEventWhitelistTests(TestCase):
    def test_event_whitelist_accepts_prompt_events_listen_only(self):
        for name in ("pass_prompt_shown", "pass_prompt_answered"):
            out = validate_batch({"events": [{"event": name, "format": "listen"}]})
            self.assertEqual((out[0].event, out[0].title, out[0].format), (name, None, "listen"))
            for bad in ({"event": name}, {"event": name, "format": "read"}, {"event": name, "format": "watch"},
                        {"event": name, "format": "listen", "title": str(uuid.uuid4())}):
                with self.assertRaises(Exception):
                    validate_batch({"events": [bad]})

    def test_untitled_prompt_rows_satisfy_the_table_constraint(self):
        from datetime import date
        FunnelDailyCount.objects.create(day=date.today(), event="pass_prompt_shown", title=None, format="listen", region="IN", count=1)
