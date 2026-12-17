"""Offline F1 contract tests. The store/transport are fakes, not deployment proof."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from copy import deepcopy
from dataclasses import replace
from threading import Event, Lock
import unittest
from eav.youtube_release import NotSent, PrivateUploadPlan, PrivateUploader, Refusal


class Store:
    def __init__(self):
        self.lock = Lock()
        self.rows = {}
        self.writes = 0
        self.fail_write = None

    @contextmanager
    def locked(self, key):
        with self.lock:
            yield

    def read(self, key):
        return deepcopy(self.rows.get(key))

    def write(self, key, row):
        self.writes += 1
        if self.writes == self.fail_write:
            raise OSError("test storage failure")
        self.rows[key] = deepcopy(row)


def video(**changes):
    value = {"id": "video_01", "snippet": {"channelId": "channel_01"},
             "status": {"privacyStatus": "private", "uploadStatus": "processed"},
             "processingDetails": {"processingStatus": "succeeded"}}
    value.update(changes)
    return value


class FakeTransport:
    def __init__(self):
        self.channel = "channel_01"
        self.inserts = 0
        self.requests = []
        self.response = video()
        self.recovered = video()
        self.remote = video()
        self.error = None
        self.entered = self.resume = None

    def authenticated_channel(self, *, timeout):
        return self.channel

    def insert_private(self, plan, request, *, timeout):
        self.inserts += 1
        self.requests.append((request, timeout))
        if self.entered:
            self.entered.set()
            if not self.resume.wait(2):
                raise TimeoutError()
        if self.error:
            raise self.error
        return deepcopy(self.response)

    def get_video(self, video_id, *, part, timeout):
        self.part = part
        return deepcopy(self.remote)

    def recover(self, plan, *, timeout):
        return deepcopy(self.recovered)


class ReleaseTests(unittest.TestCase):
    def setUp(self):
        self.plan = PrivateUploadPlan("release_01", "channel_01", "a" * 64,
                                      "Earth", "Source-backed documentary", "27", False, True)
        self.store = Store()
        self.transport = FakeTransport()
        self.u = PrivateUploader(self.store, self.transport)

    def test_private_explicit_and_remote_processing_required(self):
        self.assertEqual(self.u.run(self.plan)["state"], "UPLOADED")
        request, timeout = self.transport.requests[0]
        self.assertEqual(request["part"], "snippet,status")
        self.assertIs(request["notifySubscribers"], False)
        self.assertEqual(request["body"]["status"]["privacyStatus"], "private")
        self.assertNotIn("publishAt", request["body"]["status"])
        self.assertNotIn("channelId", request["body"]["snippet"])
        self.assertEqual(timeout, 60)
        self.assertEqual(self.u.refresh(self.plan)["state"], "VERIFIED")
        self.assertEqual(self.transport.part, "snippet,status,processingDetails")

    def test_repeated_request_does_not_insert(self):
        for _ in range(10):
            self.u.run(self.plan)
        self.assertEqual(self.transport.inserts, 1)

    def test_same_artifact_new_release_id_cannot_duplicate(self):
        self.u.run(self.plan)
        with self.assertRaises(Refusal):
            self.u.run(replace(self.plan, release_id="another_release"))
        self.assertEqual(self.transport.inserts, 1)

    def test_metadata_change_is_not_a_second_upload(self):
        self.u.run(self.plan)
        with self.assertRaises(Refusal):
            self.u.run(replace(self.plan, title="Different title"))
        self.assertEqual(self.transport.inserts, 1)

    def test_wrong_authenticated_channel_stops_before_insert(self):
        self.transport.channel = "wrong_channel"
        with self.assertRaises(Refusal):
            self.u.run(self.plan)
        self.assertEqual(self.transport.inserts, 0)
        self.assertEqual(self.store.rows, {})

    def test_concurrent_duplicate_is_one_insert(self):
        self.transport.entered, self.transport.resume = Event(), Event()
        with ThreadPoolExecutor(max_workers=2) as pool:
            first = pool.submit(self.u.run, self.plan)
            self.assertTrue(self.transport.entered.wait(2))
            second = pool.submit(PrivateUploader(self.store, self.transport).run, self.plan)
            self.transport.resume.set()
            self.assertEqual(first.result(timeout=3)["state"], "UPLOADED")
            self.assertEqual(second.result(timeout=3)["state"], "UPLOADED")
        self.assertEqual(self.transport.inserts, 1)

    def test_timeout_never_reinserts_or_leaks_exception(self):
        self.transport.error = TimeoutError("sensitive-provider-error")
        for _ in range(5):
            result = self.u.run(self.plan)
            self.assertEqual(result["state"], "UNCERTAIN")
            self.assertNotIn("sensitive-provider-error", str(result))
        self.assertEqual(self.transport.inserts, 1)

    def test_known_unsent_retry_bound(self):
        self.transport.error = NotSent()
        u = PrivateUploader(self.store, self.transport, max_attempts=3)
        for _ in range(8):
            result = u.run(self.plan)
        self.assertEqual(result["state"], "NOT_SENT")
        self.assertEqual(result["attempts"], 3)
        self.assertEqual(self.transport.inserts, 3)

    def test_crash_after_dispatch_cannot_duplicate_after_restart(self):
        self.store.fail_write = 2  # SENDING committed; provider responded; next storage write fails
        with self.assertRaises(OSError):
            self.u.run(self.plan)
        restarted = PrivateUploader(self.store, self.transport)
        self.assertEqual(restarted.run(self.plan)["state"], "SENDING")
        self.assertEqual(restarted.reconcile(self.plan)["state"], "UPLOADED")
        self.assertEqual(restarted.refresh(self.plan)["state"], "VERIFIED")
        self.assertEqual(self.transport.inserts, 1)

    def test_unresolved_recovery_cannot_insert(self):
        self.transport.error = TimeoutError()
        self.u.run(self.plan)
        self.transport.recovered = None
        for _ in range(3):
            self.assertEqual(self.u.reconcile(self.plan)["state"], "UNCERTAIN")
            self.u.run(self.plan)
        self.assertEqual(self.transport.inserts, 1)

    def test_malformed_or_wrong_private_receipts_hold(self):
        for resource in (None, {}, video(snippet=None), video(snippet=[]), video(status=None),
                         video(id=True), video(snippet={"channelId": "wrong"}),
                         video(status={"privacyStatus": "public"})):
            with self.subTest(resource=resource):
                store, transport = Store(), FakeTransport()
                transport.response = resource
                uploader = PrivateUploader(store, transport)
                self.assertEqual(uploader.run(self.plan)["state"], "HOLD")
                uploader.run(self.plan)
                self.assertEqual(transport.inserts, 1)

    def test_remote_failure_or_wrong_identity_holds(self):
        for resource in (None, video(id="different"), video(snippet={"channelId": "wrong"}),
                         video(status={"privacyStatus": "public"}),
                         video(status={"privacyStatus": "private", "uploadStatus": "rejected"}),
                         video(processingDetails={"processingStatus": "failed"})):
            with self.subTest(resource=resource):
                store, transport = Store(), FakeTransport()
                uploader = PrivateUploader(store, transport)
                uploader.run(self.plan)
                transport.remote = resource
                self.assertEqual(uploader.refresh(self.plan)["state"], "HOLD")
                self.assertEqual(transport.inserts, 1)

    def test_missing_or_pending_processing_is_not_verified(self):
        for details in (None, {}, {"processingStatus": "processing"}):
            with self.subTest(details=details):
                self.u.run(self.plan)
                self.transport.remote = video(processingDetails=details)
                self.assertEqual(self.u.refresh(self.plan)["state"], "UPLOADED")
        self.assertEqual(self.transport.inserts, 1)

    def test_corrupt_journal_refuses_without_insert(self):
        self.u.run(self.plan)
        self.store.rows[self.plan.key]["media_sha256"] = "b" * 64
        with self.assertRaises(Refusal):
            self.u.run(self.plan)
        self.assertEqual(self.transport.inserts, 1)

    def test_initial_durable_write_failure_prevents_dispatch(self):
        self.store.fail_write = 1
        with self.assertRaises(OSError):
            self.u.run(self.plan)
        self.assertEqual(self.transport.inserts, 0)

    def test_process_interruption_leaves_pending_without_retry(self):
        self.transport.error = KeyboardInterrupt()
        with self.assertRaises(KeyboardInterrupt):
            self.u.run(self.plan)
        self.assertEqual(PrivateUploader(self.store, self.transport).run(self.plan)["state"], "SENDING")
        self.assertEqual(self.transport.inserts, 1)

    def test_unhashable_or_unknown_journal_state_refuses(self):
        self.u.run(self.plan)
        for state in ([], {}, "MADE_UP"):
            self.store.rows[self.plan.key]["state"] = state
            with self.subTest(state=state), self.assertRaises(Refusal):
                self.u.run(self.plan)
        self.assertEqual(self.transport.inserts, 1)

    def test_a_failed_read_invalidates_previously_verified_receipt(self):
        self.u.run(self.plan)
        self.assertEqual(self.u.refresh(self.plan)["state"], "VERIFIED")
        def failed_read(*args, **kwargs):
            raise TimeoutError("sensitive-provider-error")
        self.transport.get_video = failed_read
        result = self.u.refresh(self.plan)
        self.assertEqual(result["state"], "UPLOADED")
        self.assertNotIn("sensitive-provider-error", str(result))
        self.assertEqual(self.transport.inserts, 1)

    def test_invalid_plan_and_bounds(self):
        for changes in ({"media_sha256": "bad"}, {"title": ""}, {"channel_id": "https://bad"},
                        {"made_for_kids": 0}, {"contains_synthetic_media": None},
                        {"category_id": True}, {"description": "<bad>"}):
            with self.subTest(changes=changes), self.assertRaises(Refusal):
                replace(self.plan, **changes)
        for timeout in (True, 0, -1, 121, float("nan"), float("inf")):
            with self.subTest(timeout=timeout), self.assertRaises(Refusal):
                PrivateUploader(self.store, self.transport, timeout=timeout)
        for attempts in (True, 0, 4, 1.5):
            with self.subTest(attempts=attempts), self.assertRaises(Refusal):
                PrivateUploader(self.store, self.transport, max_attempts=attempts)
