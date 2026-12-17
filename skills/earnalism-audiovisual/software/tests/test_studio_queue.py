"""Real file/process tests of offline queue recovery. No provider, schedule or dispatch."""
from concurrent.futures import ProcessPoolExecutor
import json
import os
from pathlib import Path
import tempfile
import unittest

from eav.studio_queue import Queue, JsonStore, Refused, due_occurrences


def contend(args):
    path, n = args
    q = Queue(JsonStore(path))
    q.submit("same", "package", "a" * 64, 0)
    return q.claim(now=10)


class QueueTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / "queue.json"
        self.q = Queue(JsonStore(self.path))

    def submit(self, **kwargs):
        return self.q.submit("job", "package", "a" * 64, 0, **kwargs)

    def test_restart_duplicate_and_semantic_conflict(self):
        first = self.submit()
        self.assertEqual(Queue(JsonStore(self.path)).submit("job", "package", "a" * 64, 0), first)
        for change in ({"kind": "analytics"}, {"payload_sha256": "b" * 64}, {"due_at": 1}):
            args = dict(key="job", kind="package", payload_sha256="a" * 64, due_at=0)
            args.update(change)
            with self.assertRaises(Refused): self.q.submit(**args)
        self.assertEqual(len(self.q.snapshot(now=0)["jobs"]), 1)
        self.assertEqual(os.stat(self.path).st_mode & 0o777, 0o600)

    def test_process_contention_has_exactly_one_claim(self):
        with ProcessPoolExecutor(max_workers=4) as ex:
            claims = list(ex.map(contend, [(str(self.path), n) for n in range(12)]))
        self.assertEqual(sum(c is not None for c in claims), 1)
        self.assertEqual(self.q.snapshot(now=10)["jobs"]["same"]["attempts"], 1)

    def test_expired_unsent_lease_can_resume_and_old_worker_is_fenced(self):
        self.submit()
        first = self.q.claim(now=0, lease_s=10)
        self.assertIsNone(Queue(JsonStore(self.path)).claim(now=10, lease_s=10))
        second = Queue(JsonStore(self.path)).claim(now=40, lease_s=10)
        self.assertNotEqual(first["lease_token"], second["lease_token"])
        with self.assertRaises(Refused): self.q.mark_dispatched("job", first["lease_token"], now=41)
        self.q.complete("job", second["lease_token"], "b" * 64, now=41)
        self.assertIsNone(self.q.claim(now=42))

    def test_crash_after_dispatch_never_retries_without_readback(self):
        self.submit()
        j = self.q.claim(now=0, lease_s=10)
        self.q.mark_dispatched("job", j["lease_token"], now=1)
        with self.assertRaises(Refused): self.q.mark_dispatched("job", j["lease_token"], now=2)
        self.assertIsNone(Queue(JsonStore(self.path)).claim(now=10))
        self.assertEqual(self.q.snapshot(now=10)["jobs"]["job"]["state"], "needs_reconciliation")
        with self.assertRaises(Refused):
            self.q.reconcile("job", outcome="unknown", evidence_sha256="c" * 64, now=11)
        self.q.reconcile("job", outcome="succeeded", evidence_sha256="c" * 64, result_sha256="b" * 64, now=11)
        self.assertIsNone(self.q.claim(now=100))

    def test_unknown_failures_hold_and_proven_unsent_is_bounded(self):
        self.submit(retry_delay_s=2)
        for attempt, now in enumerate((0, 3, 8), 1):
            j = self.q.claim(now=now)
            self.assertEqual(j["attempts"], attempt)
            self.q.fail("job", j["lease_token"], now=now + 1, proven_unsent=True)
            self.assertIsNone(self.q.claim(now=now + 1))
        self.assertEqual(self.q.snapshot(now=100)["jobs"]["job"]["state"], "dead")

    def test_uncertain_failure_requires_evidence_to_retry(self):
        self.submit()
        j = self.q.claim(now=0)
        self.q.fail("job", j["lease_token"], now=1)
        self.assertIsNone(self.q.claim(now=100))
        with self.assertRaises(Refused): self.q.reconcile("job", outcome="unsent", evidence_sha256=None, now=100)
        self.q.reconcile("job", outcome="unsent", evidence_sha256="d" * 64, now=100)
        self.assertIsNone(self.q.claim(now=129))
        self.assertEqual(self.q.claim(now=130)["attempts"], 2)

    def test_dispatched_unsent_assertion_requires_readback_hash(self):
        self.submit()
        j = self.q.claim(now=0)
        self.q.mark_dispatched("job", j["lease_token"], now=1)
        with self.assertRaises(Refused): self.q.fail("job", j["lease_token"], now=2, proven_unsent=True)
        self.assertEqual(self.q.snapshot(now=2)["jobs"]["job"]["state"], "dispatched")

    def test_upload_and_production_default_held_and_authority_rechecked(self):
        for kind in ("upload", "production"):
            self.q.submit(kind, kind, "b" * 64, 0)
        self.assertIsNone(self.q.claim(now=0))
        eligible = True
        q = Queue(JsonStore(self.path), eligible=lambda job: eligible)
        j = q.claim(now=0)
        eligible = False
        with self.assertRaises(Refused): q.mark_dispatched(j["key"], j["lease_token"], now=1)
        self.assertEqual(q.snapshot(now=1)["jobs"][j["key"]]["state"], "leased")

    def test_corrupt_state_is_preserved_and_transaction_failure_rolls_back(self):
        self.submit()
        original = self.path.read_bytes()
        def broken(doc):
            doc["jobs"].clear()
            raise RuntimeError("fixture failure")
        with self.assertRaises(RuntimeError): JsonStore(self.path).transact(broken)
        self.assertEqual(self.path.read_bytes(), original)
        for raw in (b"{", b'{"schema":"wrong","jobs":{}}'):
            self.path.write_bytes(raw)
            with self.assertRaises(Refused): self.q.claim(now=0)
            self.assertEqual(self.path.read_bytes(), raw)

    def test_completion_is_idempotent_but_not_mutable(self):
        self.submit()
        j = self.q.claim(now=0)
        a = self.q.complete("job", j["lease_token"], "b" * 64, now=1)
        self.assertEqual(self.q.complete("job", j["lease_token"], "b" * 64, now=2), a)
        with self.assertRaises(Refused): self.q.complete("job", j["lease_token"], "c" * 64, now=2)

    def test_catchup_never_skips_slots_and_refuses_bad_cursor(self):
        self.assertEqual(due_occurrences(100, 30, None, 195), [100, 130, 160, 190])
        self.assertEqual(due_occurrences(100, 30, 160, 195), [190])
        self.assertEqual(due_occurrences(100, 30, None, 99), [])
        with self.assertRaises(Refused): due_occurrences(100, 30, 101, 195)
        with self.assertRaises(Refused): due_occurrences(100, 30, None, 1000, limit=2)

    def test_invalid_numbers_bounds_and_payloads_refused_without_state(self):
        for bad in (True, float("nan"), float("inf"), -1):
            with self.assertRaises(Refused): self.q.claim(now=bad)
            with self.assertRaises(Refused): due_occurrences(0, 30, None, bad)
        for bad in (0, 4, True):
            with self.assertRaises(Refused): self.submit(max_attempts=bad)
        with self.assertRaises(Refused): self.q.submit("job", "package", "not-a-hash", 0)
        self.assertFalse(self.path.exists())

    def test_eligibility_failure_holds_without_exposing_diagnostics(self):
        self.q.submit("upload", "upload", "b" * 64, 0)
        def broken(job): raise RuntimeError("fixture-diagnostic-canary")
        q = Queue(JsonStore(self.path), eligible=broken)
        self.assertIsNone(q.claim(now=0))
        self.assertNotIn("fixture-diagnostic-canary", self.path.read_text())
        self.assertEqual(q.snapshot(now=0)["jobs"]["upload"]["attempts"], 0)

    def test_wd2_external_work_cannot_complete_before_dispatch(self):
        allowed = True
        q = Queue(JsonStore(self.path), eligible=lambda job: allowed)
        for kind in ("upload", "production"):
            with self.subTest(kind=kind):
                allowed = True
                q.submit(kind, kind, "a" * 64, 0)
                j = q.claim(now=0)
                allowed = False
                with self.assertRaises(Refused): q.complete(kind, j["lease_token"], "b" * 64, now=1)
                self.assertEqual(q.snapshot(now=1)["jobs"][kind]["state"], "leased")
                allowed = True
                q.mark_dispatched(kind, j["lease_token"], now=1)
                result = q.complete(kind, j["lease_token"], "b" * 64, now=2)
                self.assertEqual(q.complete(kind, j["lease_token"], "b" * 64, now=3), result)

    def test_wd3_expiry_backoff_persists_across_restart_and_is_bounded(self):
        self.submit(retry_delay_s=2)
        self.q.claim(now=0, lease_s=10)
        self.assertIsNone(Queue(JsonStore(self.path)).claim(now=10, lease_s=10))
        self.assertEqual(self.q.snapshot(now=10)["jobs"]["job"]["due_at"], 12)
        self.assertIsNone(self.q.claim(now=11))
        self.assertEqual(self.q.claim(now=12, lease_s=10)["attempts"], 2)
        self.assertIsNone(self.q.claim(now=22, lease_s=10))
        self.assertEqual(self.q.snapshot(now=22)["jobs"]["job"]["due_at"], 26)
        self.assertEqual(self.q.claim(now=26, lease_s=10)["attempts"], 3)
        self.assertIsNone(self.q.claim(now=36))
        self.assertEqual(self.q.snapshot(now=36)["jobs"]["job"]["state"], "dead")
