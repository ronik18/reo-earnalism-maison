"""Owner instruction, 29 Nov 2026: anonymous reading/previewing stays open and stores nothing."""
import io
from tempfile import TemporaryDirectory

from django.apps import apps
from django.core.management import call_command
from django.test import TestCase, override_settings


# Release #85 public-read rate limits keep an expiring counter keyed by an HMAC of the client network
# (accounts.services.check_rate): abuse control, not reader or child data, so it is left out of the count.
ABUSE_CONTROL = {"accounts.RateLimitBucket"}


def row_counts():
    return {model._meta.label: model._default_manager.count() for model in apps.get_models()
            if model._meta.managed and not model._meta.proxy and model._meta.label not in ABUSE_CONTROL}


class AnonymousReadingStoresNothingTests(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.media = TemporaryDirectory(prefix="maison-nochild-test-")
        cls.override = override_settings(MEDIA_ROOT=cls.media.name, MAISON_LOCAL_FIXTURES=True)
        cls.override.enable()
        super().setUpClass()

    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        cls.override.disable()
        cls.media.cleanup()

    @classmethod
    def setUpTestData(cls):
        call_command("seed_local_pilot", stdout=io.StringIO())
        cls.edition = "20000000-0000-4000-8000-000000000001"
        cls.unit = "40000000-0000-4000-8000-000000000001"

    def test_anonymous_title_and_reader_preview_work_without_storing_anything(self):
        before = row_counts()
        for path in ("/en/", "/en/titles/river-notebook-en/", f"/en/read/{self.edition}/", f"/en/read/{self.edition}/{self.unit}/", "/en/privacy/", "/en/terms/"):
            with self.subTest(path=path):
                response = self.client.get(path, follow=True)
                self.assertEqual(response.status_code, 200)
        preview = self.client.get(f"/en/read/{self.edition}/{self.unit}/")
        self.assertContains(preview, "The River Notebook")
        self.assertNotContains(preview, 'id="complete-reading"')
        self.assertEqual(row_counts(), before)
        # The excluded rate-limit rows hold only an API purpose and a hashed network key; nothing about the reader.
        from accounts.models import RateLimitBucket
        self.assertTrue(all(purpose.startswith("api_") for purpose in RateLimitBucket.objects.values_list("purpose", flat=True)))
        self.assertNotIn("sessionid", self.client.cookies)


class ChildDataCopyTests(TestCase):
    def test_privacy_and_terms_say_adults_only_and_how_a_parent_asks_for_deletion(self):
        from .legal import PRIVACY, TERMS
        children = [row for row in PRIVACY if row[0] == "Children"]
        self.assertEqual(len(children), 1)
        self.assertIn("18 or older", children[0][2])
        self.assertIn("do not knowingly collect", children[0][2])
        self.assertIn("parent or legal guardian can write to sales@reoenterprise.org", children[0][2])
        self.assertIn("never delete an account only because someone names its email address", children[0][2])
        self.assertIn("Request account deletion", children[0][2])
        self.assertIn("email address recorded for that parent or guardian", children[0][2])
        self.assertIn("শুধু একটি ইমেল ঠিকানা জানালেই", children[0][3])
        self.assertIn("১৮", children[0][3])
        self.assertIn("sales@reoenterprise.org", children[0][3])
        accounts = [row for row in TERMS if row[0] == "Accounts and permitted use"][0]
        self.assertIn("adults aged 18 or older", accounts[2])
        self.assertIn("১৮", accounts[3])
        for flag in (True, False):
            with self.subTest(india_first=flag), self.settings(INDIA_FIRST_LAUNCH_ENABLED=flag):
                privacy = self.client.get("/en/privacy/").content.decode()
                terms = self.client.get("/en/terms/").content.decode()
                self.assertIn("do not knowingly collect personal information from children", privacy)
                self.assertIn("ask sales@reoenterprise.org to delete it, verified as the privacy notice describes", terms)
                self.assertNotIn("Parents and younger readers", privacy)
                self.assertNotIn("readers of any age can create an account", terms)
