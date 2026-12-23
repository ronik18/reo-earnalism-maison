"""IndexNow: the public key file, what gets queued on publication and once from the sitemap, and the submission."""
import io
import json
from unittest import mock

from django.core.management import call_command
from django.test import TestCase, override_settings

from core.api import DomainError
from core.models import OutboxJob
from library.models import Revision
from operations import indexnow

ORIGIN = "https://theearnalism.com"
EN = "20000000-0000-4000-8000-000000000001"
LIVE = dict(LOCAL=False, PUBLIC_BASE_URL=ORIGIN, INDEXNOW_ENABLED=True)


class FakeResponse:
    def __init__(self, status):
        self.status = status

    def read(self, *_):
        return b""


class FakeConnection:
    sent = []
    status = 202

    def __init__(self, host, **_):
        self.host = host

    def request(self, method, path, body, headers):
        FakeConnection.sent.append((self.host, method, path, json.loads(body), headers))

    def getresponse(self):
        return FakeResponse(FakeConnection.status)

    def close(self):
        pass


@override_settings(MAISON_LOCAL_FIXTURES=True, LOCAL=True, PUBLIC_BASE_URL=ORIGIN)
class IndexNowTests(TestCase):
    def setUp(self):
        call_command("seed_local_pilot", stdout=io.StringIO())
        FakeConnection.sent, FakeConnection.status = [], 202

    def jobs(self):
        return list(OutboxJob.objects.filter(kind="indexnow_submit").order_by("created_at"))

    def test_the_key_file_proves_the_host(self):
        response = self.client.get(f"/{indexnow.KEY}.txt")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.content.decode(), indexnow.KEY)
        self.assertTrue(response["Content-Type"].startswith("text/plain"))
        self.assertEqual(self.client.get("/0000000000000000000000000000000.txt").status_code, 404)

    def test_bing_webmaster_verification_file_is_served_at_the_root(self):
        response = self.client.get("/BingSiteAuth.xml")
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response["Content-Type"].startswith("application/xml"))
        self.assertIn("<user>322D407C484ABE30C380DF0F4221EF76</user>", response.content.decode())

    def test_local_builds_never_queue(self):
        from operations.cache import queue_catalog_purge
        queue_catalog_purge(Revision.objects.get(edition_id=EN, state="live"))
        self.assertEqual(indexnow.queue_sitemap_once(), {"status": "not_needed"})
        self.assertEqual(self.jobs(), [])

    def test_a_publication_change_queues_its_title_and_tracks_once(self):
        from learning.models import Track
        from operations.cache import queue_catalog_purge
        revision = Revision.objects.get(edition_id=EN, state="live")
        with override_settings(**LIVE):
            queue_catalog_purge(revision)
            queue_catalog_purge(revision)  # the same revision state is not queued twice
        [job] = self.jobs()
        urls = job.payload["urls"]
        self.assertIn(f"{ORIGIN}/en/titles/{EN}/", urls)
        for track in Track.objects.filter(edition_id=EN, published=True):
            self.assertIn(f"{ORIGIN}/en/tracks/{track.id}/", urls)
        self.assertTrue(all(url.startswith(ORIGIN + "/en/") for url in urls))

    def test_the_sitemap_is_submitted_once_per_generation(self):
        with override_settings(**LIVE):
            first = indexnow.queue_sitemap_once()
            self.assertEqual(indexnow.queue_sitemap_once(), {"status": "not_needed"})
        self.assertEqual(first["status"], "queued")
        [job] = self.jobs()
        from types import SimpleNamespace
        from web.seo import sitemap_entries
        with override_settings(**LIVE):
            expected = sorted(loc for loc, _ in sitemap_entries(SimpleNamespace(territory="IN")))
        self.assertEqual(job.payload["urls"], expected)
        self.assertIn(f"{ORIGIN}/en/", expected)

    def test_submission_sends_the_key_and_only_this_hosts_urls(self):
        with override_settings(**LIVE), mock.patch("operations.indexnow.http.client.HTTPSConnection", FakeConnection):
            result = indexnow.submit({"urls": [f"{ORIGIN}/en/", "https://elsewhere.example/x"]})
        self.assertEqual(result["status"], "accepted")
        [(host, method, path, body, headers)] = FakeConnection.sent
        self.assertEqual((host, method, path), ("api.indexnow.org", "POST", "/indexnow"))
        self.assertEqual(body, {"host": "theearnalism.com", "key": indexnow.KEY,
                                "keyLocation": f"{ORIGIN}/{indexnow.KEY}.txt", "urlList": [f"{ORIGIN}/en/"]})

    def test_refusals_stop_and_throttling_retries(self):
        cases = {403: "provider_not_qualified", 422: "provider_not_qualified", 429: "provider_rate_limited",
                 503: "provider_request_failed"}
        for status, code in cases.items():
            FakeConnection.status = status
            with override_settings(**LIVE), mock.patch("operations.indexnow.http.client.HTTPSConnection", FakeConnection):
                with self.assertRaises(DomainError) as raised:
                    indexnow.submit({"urls": [f"{ORIGIN}/en/"]})
            self.assertEqual(raised.exception.code, code, status)

    def test_the_maintenance_cron_sends_queued_submissions(self):
        from core.jobs import run_due_jobs
        with override_settings(**LIVE):
            indexnow.queue_sitemap_once()
            with mock.patch("operations.indexnow.http.client.HTTPSConnection", FakeConnection):
                run_due_jobs(limit=5, max_seconds=10)
        [job] = self.jobs()
        self.assertEqual(job.status, "done", job.error_code)
        self.assertEqual(job.result["status"], "accepted")
        self.assertEqual(len(FakeConnection.sent), 1)
