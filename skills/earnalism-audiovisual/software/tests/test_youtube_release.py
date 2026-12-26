"""Fake-transport F1 tests. No credential, real provider, media upload or publish."""
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from dataclasses import replace
from datetime import datetime, timedelta, timezone
from hashlib import sha256
import json
from pathlib import Path
import tempfile
from threading import Event
import unittest
from unittest.mock import patch
from urllib.parse import urlsplit
from eav import youtube_release as y, releasegate

NOW = datetime(2026, 12, 17, 5, tzinfo=timezone.utc)
LIMITS = {"general": 10000, "video_uploads": 100}
AUTH_CANARY = "test-auth-canary-never-persist"
SESSION = "https://www.googleapis.com/upload/youtube/v3/videos?upload_id=test-session-canary"


def publication_fixture(path, film_path, metadata, channel_id=None, platform="youtube", repo_root=None, now=None):
    """Canonical-API unit double only: not rights, policy, independent AV or release acceptance.

    Unit transport tests exercise the caller boundary and state machine. Full legal
    acceptance needs the real publication-contract fixture in test_release_integration.
    """
    picture = b"\x89PNG\r\n\x1a\n" + b"x" * 10
    captions = b"1\n00:00:00,000 --> 00:00:01,000\nHello\n"
    artifacts = {role: {"path": "fixture-" + role, "sha256": "a" * 64}
                 for role in ("video", "audio", "captions", "thumbnail", "title", "description")}
    artifacts["video"].update(path=str(film_path), sha256=sha256(Path(film_path).read_bytes()).hexdigest())
    artifacts["thumbnail"].update(sha256=sha256(picture).hexdigest(), mime="image/png")
    artifacts["captions"].update(sha256=sha256(captions).hexdigest(), language="en", format="srt")
    return {"ok": True, "verdict": "PASS", "film_sha256": artifacts["video"]["sha256"], "reasons": [],
            "publication": {"package_sha256": "c" * 64,
                            "metadata_sha256": sha256(y._canonical(metadata).encode()).hexdigest(),
                            "channel_id": channel_id, "platform": platform, "artifacts": artifacts}}


class Fake:
    def __init__(self, release):
        self.release = release
        self.calls, self.sessions = [], {}
        self.inserts = 0
        self.offset = 0
        self.response = None
        self.chunk_statuses = []
        self.channel = "channel_01"
        self.crash_insert = False
        self.bad_json = False
        self.unknown_read = False
        self.location = SESSION
        self.started = self.unblock = None

    def store_session(self, key, uri):
        self.sessions[key] = uri

    def load_session(self, key):
        return self.sessions.get(key)

    def resource(self):
        meta = self.release["metadata"]
        return {"id": "video_01", "snippet": {"channelId": "channel_01", **{k: meta[k] for k in
                ("title", "description", "categoryId", "defaultLanguage", "tags")}},
                "status": {"privacyStatus": "private", "selfDeclaredMadeForKids": False,
                           "containsSyntheticMedia": True, "uploadStatus": "processed"},
                "contentDetails": {"duration": "PT6S"}, "processingDetails": {"processingStatus": "succeeded"}}

    def __call__(self, method, url, headers, body):
        self.calls.append((method, url, deepcopy(headers), body))
        path = urlsplit(url).path
        if path.endswith("/channels"):
            return 200, {}, {"items": [{"id": self.channel, "kind": "youtube#channel"}]}
        if method == "POST" and path.endswith("/videos"):
            self.inserts += 1
            if self.started:
                self.started.set()
                if not self.unblock.wait(3):
                    raise TimeoutError("fake")
            if self.crash_insert:
                raise TimeoutError(AUTH_CANARY)
            return 200, {"Location": self.location}, b""
        if method == "PUT":
            if self.chunk_statuses:
                return self.chunk_statuses.pop(0)
            if headers["Content-Range"].startswith("bytes */"):
                if self.offset >= len(Path(self.release["film_path"]).read_bytes()):
                    return 201, {}, self.response if self.response is not None else self.resource()
                return 308, {"Range": f"bytes=0-{self.offset - 1}"} if self.offset else {}, b""
            self.offset += len(body)
            if self.offset >= len(Path(self.release["film_path"]).read_bytes()):
                return 201, {}, self.response if self.response is not None else self.resource()
            return 308, {"Range": f"bytes=0-{self.offset - 1}"}, b""
        if path.endswith("/videos"):
            if self.unknown_read:
                raise TimeoutError(AUTH_CANARY)
            if self.bad_json:
                return 200, {}, b"not JSON"
            v = self.response if self.response is not None else self.resource()
            v = deepcopy(v)
            if isinstance(v, dict) and isinstance(v.get("status"), dict):
                v["status"].pop("containsSyntheticMedia", None)  # actual documented list behaviour
            return 200, {}, {"items": [v]}
        if path.endswith("/thumbnails/set"):
            return 200, {}, {"items": [{"default": {"width": 512}}]}
        if path.endswith("/captions"):
            return 200, {}, {"id": "caption_01", "snippet": {"videoId": "video_01", "language": "en", "name": "English"}}
        raise AssertionError("Unexpected fake request")


class ReleaseTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        film = self.root / "film.mp4"; film.write_bytes(b"f" * 600000)
        digest = sha256(film.read_bytes()).hexdigest()
        self.release = {"channel_id": "channel_01", "film_path": str(film), "film_sha256": digest,
                        "acceptance": {"verdict": "ACCEPTED", "film_sha256": digest, "contract_sha256": "b" * 64},
                        "metadata": {"title": "Earth", "description": "Source-backed documentary", "categoryId": "27",
                                     "defaultLanguage": "en", "tags": ["science", "planet Earth"],
                                     "privacyStatus": "private", "selfDeclaredMadeForKids": False, "containsSyntheticMedia": True},
                        "duration_seconds": 6}
        self.canonical = patch.object(releasegate, "verify_publication", publication_fixture, create=True)
        self.canonical.start(); self.addCleanup(self.canonical.stop)
        self.claim_log = self.root / 'unit-claim-log.txt'; self.claim_log.write_text('no claim')
        self.policy_evidence = self.root / 'unit-policy.txt'; self.policy_evidence.write_text('current policy')
        self.guard_clock, self.guard_expiry = [0], [100]
        self.guard_api = patch.object(releasegate, 'publication_guard', self.publication_guard_fixture, create=True)
        self.guard_api.start(); self.addCleanup(self.guard_api.stop)
        self.decision = self.root / "decision.json"
        doc = {"schema": "eav.release-decision/1", "unit_fixture": True}
        doc["decision_sha256"] = sha256(y._canonical(doc).encode()).hexdigest()
        self.decision.write_text(json.dumps(doc))
        self.bind(self.release)
        self.p = y.plan(self.release)
        self.fake = Fake(self.release)
        self.ledger = self.root / "ledger.jsonl"
        self.auth = lambda: {"Authorization": AUTH_CANARY}

    def bind(self, release):
        """Explicit synthetic re-approval when a state-machine test changes its request."""
        release["publication"] = y.publication_binding(self.decision, release["film_path"], release["metadata"],
                                                     release["channel_id"])
        return release

    def publication_guard_fixture(self, decision_path, film_path, metadata, channel_id, platform):
        """API-shape double only; real canonical stat/deadline implementation is tested separately."""
        paths = (self.claim_log, self.policy_evidence, self.decision)
        def signature(path):
            st = path.stat()
            return (str(path.resolve()), st.st_dev, st.st_ino, st.st_size, st.st_mtime_ns, st.st_ctime_ns)
        before = [signature(path) for path in paths]
        def checkpoint():
            if self.guard_clock[0] >= self.guard_expiry[0] or [signature(path) for path in paths] != before:
                raise ValueError('synthetic control evidence changed or expired')
        return checkpoint

    def run_upload(self, **kw):
        return y.execute(self.p, self.ledger, self.fake, self.auth, now=NOW, quota_limit=LIMITS, **kw)

    def resume(self, **kw):
        return y.resume(self.ledger, self.p.release_key, self.fake, self.auth, expected=self.p,
                        now=NOW + timedelta(seconds=20), quota_limit=LIMITS, **kw)

    def rows(self):
        return [json.loads(line) for line in self.ledger.read_text().splitlines()]

    def test_complete_private_flow_and_no_secrets(self):
        result = self.run_upload(chunk_size=256 * 1024)
        self.assertEqual(result["state"], "verified")
        self.assertEqual(result["disclosure"], {"sent": True, "echoed_on_insert": True, "verified_by_read": False})
        self.assertEqual(self.fake.inserts, 1)
        post = next(c for c in self.fake.calls if c[0] == "POST")
        body = json.loads(post[3])
        self.assertEqual(body["status"]["privacyStatus"], "private")
        self.assertIn("part=snippet,status", post[1])
        self.assertIn("notifySubscribers=false", post[1])
        for text in (self.ledger.read_text(), str(result), str(y.reconcile(self.ledger))):
            self.assertNotIn(AUTH_CANARY, text)
            self.assertNotIn("test-session-canary", text)
        self.assertEqual(y.reconcile(self.ledger)["quota"]["2026-12-16:general"]["settled"], 2)
        self.assertEqual(y.reconcile(self.ledger)["quota"]["2026-12-16:video_uploads"]["settled"], 1)

    def test_replay_and_metadata_conflict_do_not_insert(self):
        self.run_upload()
        count = len(self.fake.calls)
        self.run_upload()
        self.assertEqual(len(self.fake.calls), count)
        changed = deepcopy(self.release); changed["metadata"]["title"] = "Another title"
        with self.assertRaises(y.Refused):
            y.execute(y.plan(changed), self.ledger, self.fake, self.auth, now=NOW, quota_limit=LIMITS)
        self.assertEqual(self.fake.inserts, 1)

    def test_actual_file_changed_before_dispatch_refuses(self):
        Path(self.p.film_path).write_bytes(b"changed")
        with self.assertRaises(y.Refused):
            self.run_upload()
        self.assertEqual(self.fake.calls, [])

    def test_nonaccepted_mismatched_or_forged_plan_refuses(self):
        for change in ({"verdict": "REJECTED"}, {"film_sha256": "c" * 64}, {"contract_sha256": "bad"}):
            r = deepcopy(self.release); r["acceptance"].update(change)
            with self.subTest(change=change), self.assertRaises(y.Refused):
                y.plan(r)
        with self.assertRaises(y.Refused):
            y.execute(replace(self.p, acceptance_verdict="REJECTED"), self.ledger, self.fake, self.auth, now=NOW, quota_limit=LIMITS)
        self.assertEqual(self.fake.calls, [])

    def test_public_adults_and_metadata_validation(self):
        for k, v in (("privacyStatus", "public"), ("privacyStatus", "unlisted"), ("selfDeclaredMadeForKids", True),
                     ("containsSyntheticMedia", None), ("title", ""), ("tags", []), ("defaultLanguage", "")):
            r = deepcopy(self.release); r["metadata"][k] = v
            with self.subTest(k=k), self.assertRaises(y.Refused):
                y.plan(r)
        r = deepcopy(self.release); r["metadata"]["description"] = "অ" * 5000
        y.plan(self.bind(r))  # format-only unit control with explicit synthetic re-approval
        r["metadata"]["description"] += "অ"
        with self.assertRaises(y.Refused):
            y.plan(r)

    def test_quota_preflight_refuses_before_any_call(self):
        for limits in ({"general": 1, "video_uploads": 100}, {"general": 10, "video_uploads": 0}, {"general": True, "video_uploads": 10}):
            with self.subTest(limits=limits), self.assertRaises(y.Refused):
                y.execute(self.p, self.ledger, self.fake, self.auth, now=NOW, quota_limit=limits)
        self.assertEqual(self.fake.calls, [])

    def test_concurrent_duplicate_is_one_upload(self):
        self.fake.started, self.fake.unblock = Event(), Event()
        with ThreadPoolExecutor(max_workers=2) as pool:
            first = pool.submit(self.run_upload)
            self.assertTrue(self.fake.started.wait(3))
            second = pool.submit(self.run_upload)
            self.fake.unblock.set()
            self.assertEqual(first.result(timeout=5)["state"], "verified")
            self.assertEqual(second.result(timeout=5)["state"], "verified")
        self.assertEqual(self.fake.inserts, 1)

    def test_ambiguous_insert_holds_and_never_reinserts(self):
        self.fake.crash_insert = True
        with self.assertRaises(y.Refused) as exc:
            self.run_upload()
        self.assertNotIn(AUTH_CANARY, str(exc.exception))
        self.assertEqual(self.run_upload()["state"], "upload_started")
        result = self.resume()
        self.assertEqual(result["state"], "stopped")
        self.assertEqual(result["action_required"], "recover_upload_session")
        self.assertEqual(self.fake.inserts, 1)
        counts = y.reconcile(self.ledger)["quota"]
        self.assertEqual(counts["2026-12-16:video_uploads"]["reserved"], 1)

    def test_5xx_recovery_uses_same_session(self):
        self.fake.chunk_statuses = [(503, {}, b"")]
        self.assertEqual(self.run_upload()["state"], "upload_started")
        self.assertEqual(self.resume()["state"], "verified")
        self.assertEqual(self.fake.inserts, 1)
        puts = [c for c in self.fake.calls if c[0] == "PUT"]
        self.assertTrue(puts[1][2]["Content-Range"].startswith("bytes */"))

    def test_bounded_chunks_resume_from_server_range(self):
        result = self.run_upload(chunk_size=256 * 1024, max_chunks=1)
        self.assertEqual(result["offset"], 256 * 1024)
        self.assertEqual(self.resume(chunk_size=256 * 1024)["state"], "verified")
        self.assertEqual(self.fake.inserts, 1)
        self.assertIn("bytes 262144-524287/600000", [c[2].get("Content-Range") for c in self.fake.calls])

    def test_invalid_range_and_untrusted_location_hold(self):
        self.fake.chunk_statuses = [(308, {"Range": "bytes=0-9999999"}, b"")]
        self.assertEqual(self.run_upload()["state"], "stopped")
        other = self.root / "other.jsonl"; self.fake.location = "https://evil.invalid/upload"
        result = y.execute(self.p, other, self.fake, self.auth, now=NOW, quota_limit=LIMITS)
        self.assertEqual(result["state"], "stopped")
        self.assertFalse(any("evil.invalid" in c[1] for c in self.fake.calls))

    def test_missing_echo_or_wrong_channel_privacy_holds(self):
        for kind in ("echo", "channel", "privacy"):
            f = Fake(self.release); resource = f.resource()
            if kind == "echo": resource["status"].pop("containsSyntheticMedia")
            if kind == "channel": resource["snippet"]["channelId"] = "wrong"
            if kind == "privacy": resource["status"]["privacyStatus"] = "public"
            f.response = resource
            result = y.execute(self.p, self.root / (kind + ".jsonl"), f, self.auth, now=NOW, quota_limit=LIMITS)
            self.assertEqual(result["state"], "refused")
            self.assertIn("action_required", result)

    def test_remote_metadata_duration_audience_mismatch_refuses(self):
        self.run_upload()
        for field in ("title", "description", "categoryId", "defaultLanguage", "tags", "channelId"):
            resource = self.fake.resource(); resource["snippet"][field] = [] if field == "tags" else "wrong"
            self.fake.response = resource
            result = y.verify("video_01", self.p, self.fake, self.auth, ledger_path=self.ledger, now=NOW, quota_limit=LIMITS)
            self.assertEqual(result["state"], "refused")
        resource = self.fake.resource(); resource["contentDetails"]["duration"] = "PT9S"; self.fake.response = resource
        self.assertEqual(y.verify("video_01", self.p, self.fake, self.auth, ledger_path=self.ledger, now=NOW, quota_limit=LIMITS)["state"], "refused")
        resource = self.fake.resource(); resource["status"]["selfDeclaredMadeForKids"] = True; self.fake.response = resource
        self.assertEqual(y.verify("video_01", self.p, self.fake, self.auth, ledger_path=self.ledger, now=NOW, quota_limit=LIMITS)["state"], "refused")

    def test_malformed_response_and_unknown_read_never_verify(self):
        self.run_upload()
        self.fake.bad_json = True
        with self.assertRaises(y.Refused):
            y.verify("video_01", self.p, self.fake, self.auth, ledger_path=self.ledger, now=NOW, quota_limit=LIMITS)
        self.assertEqual(y.reconcile(self.ledger)["releases"][self.p.release_key]["state"], "uploaded")
        self.fake.bad_json = False; self.fake.unknown_read = True
        with self.assertRaises(y.Refused):
            y.verify("video_01", self.p, self.fake, self.auth, ledger_path=self.ledger, now=NOW, quota_limit=LIMITS)
        self.assertEqual(y.reconcile(self.ledger)["releases"][self.p.release_key]["state"], "uploaded")

    def test_thumbnail_and_caption_are_idempotent_and_budgeted(self):
        self.run_upload()
        image = self.root / "icon.png"; image.write_bytes(b"\x89PNG\r\n\x1a\n" + b"x" * 10)
        caption = self.root / "captions.srt"; caption.write_text("1\n00:00:00,000 --> 00:00:01,000\nHello\n")
        for _ in range(2):
            y.set_thumbnail(self.p, self.ledger, image, self.fake, self.auth, sha256=sha256(image.read_bytes()).hexdigest(), now=NOW, quota_limit=LIMITS)
            y.insert_caption(self.p, self.ledger, caption, self.fake, self.auth, sha256=sha256(caption.read_bytes()).hexdigest(), language="en", name="English", now=NOW, quota_limit=LIMITS)
        posts = [c for c in self.fake.calls if c[0] == "POST"]
        self.assertEqual(len(posts), 3)
        self.assertEqual(y.reconcile(self.ledger)["quota"]["2026-12-16:general"]["settled"], 454)
        image.write_bytes(image.read_bytes() + b"change")
        with self.assertRaises(y.Refused):
            y.set_thumbnail(self.p, self.ledger, image, self.fake, self.auth, sha256=sha256(image.read_bytes()).hexdigest(), now=NOW, quota_limit=LIMITS)

    def test_missing_anchor_duplicate_and_reordered_rows_refuse(self):
        self.run_upload()
        raw = self.ledger.read_text(); lines = raw.splitlines()
        for bad in (raw + lines[-1] + "\n", "\n".join(reversed(lines)) + "\n", raw[:-2]):
            self.ledger.write_text(bad)
            with self.assertRaises(y.Refused): y.reconcile(self.ledger)
        self.ledger.write_text(raw)
        self.ledger.unlink()
        with self.assertRaises(y.Refused): y.reconcile(self.ledger)

    def test_invalid_chunk_settings_stop_before_network(self):
        for settings in ({"chunk_size": 10}, {"chunk_size": True}, {"max_chunks": 0}, {"max_chunks": 65}):
            with self.subTest(settings=settings), self.assertRaises(y.Refused): self.run_upload(**settings)
        self.assertEqual(self.fake.calls, [])


    def test_retry_ceiling_and_retry_after_are_persistent(self):
        self.fake.chunk_statuses = [(503, {}, b""), (503, {}, b""), (503, {}, b"")]
        self.run_upload()
        with self.assertRaises(y.Refused):
            y.resume(self.ledger, self.p.release_key, self.fake, self.auth, expected=self.p,
                     now=NOW, quota_limit=LIMITS)
        self.resume()
        result = y.resume(self.ledger, self.p.release_key, self.fake, self.auth, expected=self.p,
                          now=NOW + timedelta(seconds=40), quota_limit=LIMITS)
        self.assertEqual(result["state"], "stopped")
        count = len(self.fake.calls)
        y.resume(self.ledger, self.p.release_key, self.fake, self.auth, expected=self.p,
                 now=NOW + timedelta(seconds=60), quota_limit=LIMITS)
        self.assertEqual(len(self.fake.calls), count)
        self.assertEqual(self.fake.inserts, 1)

    def test_quota_is_shared_by_different_releases(self):
        limits = {"general": 100, "video_uploads": 1}
        y.execute(self.p, self.ledger, self.fake, self.auth, now=NOW, quota_limit=limits)
        other = deepcopy(self.release); other["channel_id"] = "channel_02"
        f = Fake(other); f.channel = "channel_02"
        with self.assertRaises(y.Refused):
            y.execute(y.plan(self.bind(other)), self.ledger, f, self.auth, now=NOW, quota_limit=limits)
        self.assertEqual(f.calls, [])

    def test_quota_day_uses_pacific_midnight(self):
        # NOW is 21:00 PST on16Dec; 08:00UTC is the next quota day.
        y.execute(self.p, self.ledger, self.fake, self.auth, now=NOW, quota_limit=LIMITS)
        t = datetime(2026, 12, 17, 8, 0, tzinfo=timezone.utc)
        y.verify("video_01", self.p, self.fake, self.auth, ledger_path=self.ledger, now=lambda: t,
                 quota_limit={"general": 1, "video_uploads": 1})
        q = y.reconcile(self.ledger)["quota"]
        self.assertEqual(q["2026-12-17:general"]["settled"], 1)
        self.assertEqual(q["2026-12-16:general"]["settled"], 2)

    def test_effect_timeout_is_not_retried_and_stays_visible(self):
        self.run_upload()
        image = self.root / "image.png"; image.write_bytes(b"\x89PNG\r\n\x1a\n" + b"x" * 10)
        original = self.fake.__class__.__call__
        calls = []
        fake = self.fake
        class Interrupted(Fake):
            def __call__(self, method, url, headers, body):
                if "/thumbnails/set" in url:
                    calls.append(1)
                    raise TimeoutError(AUTH_CANARY)
                return original(fake, method, url, headers, body)
        broken = Interrupted(self.release)
        digest = sha256(image.read_bytes()).hexdigest()
        with self.assertRaises(y.Refused):
            y.set_thumbnail(self.p, self.ledger, image, broken, self.auth, sha256=digest, now=NOW, quota_limit=LIMITS)
        y.set_thumbnail(self.p, self.ledger, image, broken, self.auth, sha256=digest, now=NOW, quota_limit=LIMITS)
        self.assertEqual(len(calls), 1)
        self.assertEqual(len(y.reconcile(self.ledger)["releases"][self.p.release_key]["pending_effects"]), 1)

    def test_corrupted_video_id_is_refused_on_read(self):
        self.run_upload()
        rows = self.rows()
        rows[-1]["video_id"] = "https://unexpected.invalid"
        # Recompute only the last row, which has no successor: shape validation still must refuse.
        self.ledger.write_text("\n".join(y._canonical(r) for r in rows) + "\n")
        with self.assertRaises(y.Refused): y.reconcile(self.ledger)

    def test_pending_and_missing_processing_never_verify(self):
        self.run_upload()
        for status in ({"processingStatus": "processing"}, {}):
            v = self.fake.resource(); v["processingDetails"] = status; self.fake.response = v
            result = y.verify("video_01", self.p, self.fake, self.auth, ledger_path=self.ledger,
                              now=NOW, quota_limit=LIMITS)
            self.assertNotEqual(result["state"], "verified")

    def test_initial_journal_write_failure_prevents_dispatch(self):
        from unittest.mock import patch
        with patch.object(y._Journal, "add", side_effect=OSError("fake storage failure")):
            with self.assertRaises(y.Refused): self.run_upload()
        self.assertEqual(self.fake.calls, [])


    def test_truncated_or_stale_body_cannot_duplicate_an_upload(self):
        self.run_upload()
        raw = self.ledger.read_text()
        count = len(self.fake.calls)
        for damaged in ("", "\n".join(raw.splitlines()[:2]) + "\n", raw[:-4]):
            self.ledger.write_text(damaged)
            with self.assertRaises(y.Refused): self.run_upload()
            with self.assertRaises(y.Refused): y.reconcile(self.ledger)
        self.assertEqual(len(self.fake.calls), count)
        self.assertEqual(self.fake.inserts, 1)
        self.ledger.write_text(raw)
        self.assertEqual(self.run_upload()["state"], "verified")

    def test_replacement_after_hash_does_not_send_other_bytes(self):
        fake = self.fake
        original = fake.__class__.__call__
        class Replaced(Fake):
            def __call__(inner, method, url, headers, body):
                result = original(fake, method, url, headers, body)
                if method == "POST" and urlsplit(url).path.endswith("/videos"):
                    swap = self.root / "replacement.mp4"
                    swap.write_bytes(b"x" * self.p.size)
                    swap.replace(self.p.film_path)
                return result
        with self.assertRaises(y.Refused):
            y.execute(self.p, self.ledger, Replaced(self.release), self.auth, now=NOW, quota_limit=LIMITS)
        self.assertFalse(any(c[0] == "PUT" for c in fake.calls))
        self.assertEqual(fake.inserts, 1)

    def test_in_place_change_between_chunks_does_not_finish(self):
        fake = self.fake
        original = fake.__class__.__call__
        class Changed(Fake):
            def __call__(inner, method, url, headers, body):
                result = original(fake, method, url, headers, body)
                if method == "PUT" and body:
                    Path(self.p.film_path).write_bytes(b"x" * self.p.size)
                return result
        with self.assertRaises(y.Refused):
            y.execute(self.p, self.ledger, Changed(self.release), self.auth, now=NOW,
                      quota_limit=LIMITS, chunk_size=256 * 1024)
        self.assertEqual(len([c for c in fake.calls if c[0] == "PUT"]), 1)
        self.assertLess(fake.offset, self.p.size)

    def test_channel_timeout_and_wrong_token_can_recover_before_insert(self):
        fake = self.fake
        original = fake.__class__.__call__
        class TimedOut(Fake):
            def __call__(inner, method, url, headers, body):
                if urlsplit(url).path.endswith("/channels"):
                    raise TimeoutError(AUTH_CANARY)
                return original(fake, method, url, headers, body)
        with self.assertRaises(y.Refused):
            y.execute(self.p, self.ledger, TimedOut(self.release), self.auth, now=NOW, quota_limit=LIMITS)
        self.assertEqual(fake.inserts, 0)
        fake.channel = "wrong"
        self.assertEqual(self.resume()["state"], "refused")
        fake.channel = "channel_01"
        result = y.execute(self.p, self.ledger, fake, self.auth, now=NOW + timedelta(seconds=40), quota_limit=LIMITS)
        self.assertEqual(result["state"], "verified")
        self.assertEqual(fake.inserts, 1)

    def test_definite_session_refusal_allows_corrected_metadata_bounded(self):
        fake = self.fake
        original = fake.__class__.__call__
        class Denied(Fake):
            def __call__(inner, method, url, headers, body):
                if method == "POST" and urlsplit(url).path.endswith("/videos"):
                    fake.inserts += 1
                    return 400, {}, b""
                return original(fake, method, url, headers, body)
        denied = Denied(self.release)
        self.assertEqual(y.execute(self.p, self.ledger, denied, self.auth, now=NOW, quota_limit=LIMITS)["state"], "reserved")
        fixed = deepcopy(self.release); fixed["metadata"]["tags"] = ["corrected"]
        self.p = y.plan(self.bind(fixed)); fake.release = fixed
        self.assertEqual(self.run_upload()["state"], "verified")
        self.assertEqual(fake.inserts, 2)
        other = self.root / "denied.jsonl"
        for _ in range(4):
            result = y.execute(self.p, other, denied, self.auth, now=NOW, quota_limit=LIMITS)
        self.assertEqual(result["state"], "stopped")
        self.assertEqual(fake.inserts, 5)  # two above, exactly three on other journal
        y.reconcile(other)

    def test_processing_duration_is_not_final_duration(self):
        self.run_upload()
        for content in ({"duration": "PT0S"}, {}, None):
            v = self.fake.resource(); v["contentDetails"] = content
            v["status"]["uploadStatus"] = "uploaded"
            v["processingDetails"]["processingStatus"] = "processing"
            self.fake.response = v
            self.assertEqual(y.verify("video_01", self.p, self.fake, self.auth, ledger_path=self.ledger,
                                      now=NOW, quota_limit=LIMITS)["state"], "uploaded")
        self.fake.response["status"]["uploadStatus"] = "processed"
        self.fake.response["processingDetails"]["processingStatus"] = "succeeded"
        self.assertEqual(y.verify("video_01", self.p, self.fake, self.auth, ledger_path=self.ledger,
                                  now=NOW, quota_limit=LIMITS)["state"], "refused")

    def test_whole_second_duration_rounding_is_tolerated(self):
        self.release["duration_seconds"] = 569.6
        self.p = y.plan(self.release)
        resource = self.fake.resource(); resource["contentDetails"]["duration"] = "PT9M29S"
        self.fake.response = resource
        self.assertEqual(self.run_upload()["state"], "verified")
        resource["contentDetails"]["duration"] = "PT9M27S"
        self.assertEqual(y.verify("video_01", self.p, self.fake, self.auth, ledger_path=self.ledger,
                                  now=NOW, quota_limit=LIMITS)["state"], "refused")

    def test_successful_progress_resets_consecutive_failures(self):
        self.fake.chunk_statuses = [(503, {}, b"")]
        self.run_upload(chunk_size=256 * 1024)
        self.resume(chunk_size=256 * 1024, max_chunks=2)
        self.assertEqual(self.rows()[-1]["failures"], 0)
        self.fake.chunk_statuses = [(503, {}, b"")]
        y.resume(self.ledger, self.p.release_key, self.fake, self.auth, expected=self.p,
                 now=NOW + timedelta(seconds=40), quota_limit=LIMITS, chunk_size=256 * 1024)
        self.assertEqual(self.rows()[-1]["failures"], 1)
        self.assertEqual(y.resume(self.ledger, self.p.release_key, self.fake, self.auth, expected=self.p,
                                 now=NOW + timedelta(seconds=60), quota_limit=LIMITS)["state"], "verified")
        self.assertEqual(self.fake.inserts, 1)

    def test_text_must_already_be_trimmed_and_nfc(self):
        for field, value in (("title", " Earth"), ("description", "text "), ("title", "Cafe\u0301"),
                             ("tags", ["tag "]), ("tags", ["Cafe\u0301"])):
            r = deepcopy(self.release); r["metadata"][field] = value
            with self.subTest(field=field), self.assertRaises(y.Refused): y.plan(r)

    def test_thumbnail_definite_refusal_retries_without_stranding_video(self):
        self.run_upload()
        image = self.root / "image.png"; image.write_bytes(b"\x89PNG\r\n\x1a\n" + b"x" * 10)
        digest = sha256(image.read_bytes()).hexdigest()
        fake = self.fake; original = fake.__class__.__call__; calls = []
        class Denied(Fake):
            def __call__(inner, method, url, headers, body):
                if "/thumbnails/set" in url:
                    calls.append(1)
                    return 403, {}, b""
                return original(fake, method, url, headers, body)
        for _ in range(4):
            r = y.set_thumbnail(self.p, self.ledger, image, Denied(self.release), self.auth,
                                sha256=digest, now=NOW, quota_limit=LIMITS)
            self.assertEqual(r["state"], "verified")
        self.assertEqual(len(calls), 3)
        self.assertEqual(fake.inserts, 1)
        self.assertEqual(len(y.reconcile(self.ledger)["releases"][self.p.release_key]["pending_effects"]), 1)

    def test_caption_review_hash_is_retained_and_validated(self):
        self.run_upload()
        path = self.root / "caption.srt"; path.write_text("1\n00:00:00,000 --> 00:00:01,000\nHello\n")
        digest = sha256(path.read_bytes()).hexdigest()
        with self.assertRaises(y.Refused):
            y.insert_caption(self.p, self.ledger, path, self.fake, self.auth, sha256=digest,
                             language="en", name="English", now=NOW, quota_limit=LIMITS, review_sha256="bad")
        y.insert_caption(self.p, self.ledger, path, self.fake, self.auth, sha256=digest,
                         language="en", name="English", now=NOW, quota_limit=LIMITS, review_sha256="a" * 64)
        self.assertEqual(next(r for r in self.rows() if r.get("event") == "effect_started")["caption_review_sha256"], "a" * 64)


    def test_pending_head_recovers_each_interrupted_replacement_without_reinsert(self):
        from unittest.mock import patch
        original = y.os.replace
        for nth in range(1, 14):
            with self.subTest(write=nth):
                ledger = self.root / (str(nth) + ".jsonl")
                anchor = ledger.with_name(ledger.name + ".anchor")
                pending = anchor.with_name(anchor.name + ".pending")
                fake = Fake(self.release); writes = []
                def crash(src, dst):
                    if Path(dst) == anchor:
                        writes.append(1)
                        if len(writes) == nth:
                            raise OSError("fake crash before head replacement")
                    return original(src, dst)
                with patch.object(y.os, "replace", side_effect=crash), self.assertRaises(y.Refused):
                    y.execute(self.p, ledger, fake, self.auth, now=NOW, quota_limit=LIMITS)
                self.assertTrue(pending.exists())
                snapshot = {p: p.read_bytes() for p in (ledger, pending, anchor) if p.exists()}
                y.reconcile(ledger)  # validation only, never changes head or pending
                self.assertEqual({p: p.read_bytes() for p in snapshot}, snapshot)
                y.execute(self.p, ledger, fake, self.auth, now=NOW, quota_limit=LIMITS)
                self.assertLessEqual(fake.inserts, 1)
                self.assertFalse(pending.exists())
                # Even an ambiguous operation cannot lock out an unrelated release.
                other = deepcopy(self.release); other["channel_id"] = "channel_02"
                otherfake = Fake(other); otherfake.channel = "channel_02"
                otherfake.response = otherfake.resource(); otherfake.response["snippet"]["channelId"] = "channel_02"
                self.assertEqual(y.execute(y.plan(self.bind(other)), ledger, otherfake, self.auth,
                                           now=NOW, quota_limit=LIMITS)["state"], "verified")
                self.assertEqual(otherfake.inserts, 1)

    def test_pending_before_append_can_be_discarded_without_dispatch(self):
        from unittest.mock import patch
        original = y.os.open
        def crash(path, flags, *args):
            if Path(path) == self.ledger and flags & y.os.O_APPEND:
                raise OSError("fake crash before append")
            return original(path, flags, *args)
        with patch.object(y.os, "open", side_effect=crash), self.assertRaises(y.Refused): self.run_upload()
        self.assertEqual(self.fake.calls, [])
        self.assertEqual(self.run_upload()["state"], "verified")
        self.assertEqual(self.fake.inserts, 1)

    def test_pending_mismatch_never_adopts_an_unbound_tail(self):
        from unittest.mock import patch
        original = y.os.replace
        anchor = self.ledger.with_name(self.ledger.name + ".anchor")
        def crash(src, dst):
            if Path(dst) == anchor: raise OSError("fake crash")
            return original(src, dst)
        with patch.object(y.os, "replace", side_effect=crash), self.assertRaises(y.Refused): self.run_upload()
        pending = anchor.with_name(anchor.name + ".pending")
        obj = json.loads(pending.read_text()); obj["next"]["hash"] = "c" * 64
        pending.write_text(json.dumps(obj))
        with self.assertRaises(y.Refused): self.run_upload()
        self.assertEqual(self.fake.calls, [])

    def test_explicit_operator_resume_recovers_only_transient_same_session(self):
        self.fake.chunk_statuses = [(503, {}, b"")] * 3
        self.run_upload(); self.resume()
        result = y.resume(self.ledger, self.p.release_key, self.fake, self.auth, expected=self.p,
                          now=NOW + timedelta(seconds=40), quota_limit=LIMITS)
        self.assertEqual(result["state"], "stopped")
        count = len(self.fake.calls)
        self.assertEqual(y.resume(self.ledger, self.p.release_key, self.fake, self.auth, expected=self.p,
                                 now=NOW + timedelta(seconds=60), quota_limit=LIMITS)["state"], "stopped")
        self.assertEqual(len(self.fake.calls), count)
        with self.assertRaises(y.Refused):
            y.resume(self.ledger, self.p.release_key, self.fake, self.auth, expected=self.p,
                     now=NOW + timedelta(seconds=41), quota_limit=LIMITS, operator_retry=True)
        result = y.resume(self.ledger, self.p.release_key, self.fake, self.auth, expected=self.p,
                          now=NOW + timedelta(seconds=60), quota_limit=LIMITS, operator_retry=True)
        self.assertEqual(result["state"], "verified")
        self.assertEqual(self.fake.inserts, 1)
        self.assertTrue(any(r.get("detail") == "operator_resume_existing_session" and r.get("operator_retry") is True for r in self.rows()))
        y.reconcile(self.ledger)

    def test_operator_cannot_override_range_or_missing_session_hold(self):
        self.fake.chunk_statuses = [(308, {"Range": "bytes=0-9999999"}, b"")]
        self.run_upload(); count = len(self.fake.calls)
        with self.assertRaises(y.Refused):
            y.resume(self.ledger, self.p.release_key, self.fake, self.auth, expected=self.p,
                     now=NOW + timedelta(seconds=20), quota_limit=LIMITS, operator_retry=True)
        self.assertEqual(len(self.fake.calls), count)
        with self.assertRaises(y.Refused):
            y.resume(self.ledger, self.p.release_key, self.fake, self.auth, expected=self.p,
                     now=NOW, quota_limit=LIMITS, operator_retry="yes")

    def test_policy_refusals_do_not_consume_transport_failure_attempts(self):
        self.run_upload(chunk_size=256 * 1024, max_chunks=1)
        count = len(self.fake.calls)
        with self.assertRaises(y.QuotaRefused):
            y.resume(self.ledger, self.p.release_key, self.fake, self.auth, expected=self.p,
                     now=NOW + timedelta(seconds=20), quota_limit={"general": 1000, "video_uploads": 0})
        self.assertEqual(self.rows()[-1]["failures"], 0)
        with self.assertRaises(y.ClockRefused):
            y.resume(self.ledger, self.p.release_key, self.fake, self.auth, expected=self.p,
                     now=NOW - timedelta(seconds=1), quota_limit=LIMITS)
        self.assertEqual(self.rows()[-1]["failures"], 0)
        self.assertEqual(len(self.fake.calls), count)

    def test_equal_numeric_plan_inputs_have_one_identity(self):
        other = deepcopy(self.release); other["duration_seconds"] = 6.0; other["duration_tolerance"] = 1
        self.assertEqual(y.plan(self.bind(other)), self.p)
        self.run_upload()
        y.execute(y.plan(self.bind(other)), self.ledger, self.fake, self.auth, now=NOW, quota_limit=LIMITS)
        self.assertEqual(self.fake.inserts, 1)

    def test_reconcile_missing_path_has_no_filesystem_side_effects(self):
        missing = self.root / "never_created" / "journal.jsonl"
        with self.assertRaises(y.Refused): y.reconcile(missing)
        self.assertFalse(missing.parent.exists())
        self.run_upload(); self.ledger.unlink(); self.ledger.with_name(self.ledger.name + ".anchor").unlink()
        count = len(self.fake.calls)
        with self.assertRaises(y.Refused): self.run_upload()
        self.assertEqual(len(self.fake.calls), count)

    def test_failed_lock_publication_never_dispatches_or_leaves_an_init_file(self):
        from unittest.mock import patch
        with patch.object(y.os, "link", side_effect=PermissionError("test publication refused")):
            with self.assertRaisesRegex(y.Refused, "Private upload journal unavailable"):
                self.run_upload()
        self.assertEqual(self.fake.calls, [])
        self.assertFalse(self.ledger.exists())
        self.assertFalse(Path(str(self.ledger) + ".lock").exists())
        self.assertFalse(list(self.root.glob("*.lock.init-*")))

    def test_unpublished_lock_creator_cannot_refuse_a_concurrent_first_upload(self):
        """Force the old visible-but-unlocked sentinel interleaving, using fakes."""
        import multiprocessing
        import time
        from unittest.mock import patch
        ctx = multiprocessing.get_context("fork")
        paused, release_creator, queue = ctx.Event(), ctx.Event(), ctx.Queue()
        calls = self.root / "initialisation_fake_inserts.txt"
        p, release, ledger = self.p, self.release, self.ledger
        class Counted(Fake):
            def __call__(inner, method, url, headers, body):
                if method == "POST" and urlsplit(url).path.endswith("/videos"):
                    with calls.open("a") as f: f.write("insert\n")
                    time.sleep(0.1)  # deliberate slow fake writer; no network
                return super().__call__(method, url, headers, body)
        def worker(pause_creator):
            original, first = y.fcntl.flock, True
            def controlled_flock(fd, operation):
                nonlocal first
                if pause_creator and first:
                    first = False
                    paused.set()
                    if not release_creator.wait(10):
                        raise TimeoutError("test lock creator was not released")
                return original(fd, operation)
            try:
                with patch.object(y.fcntl, "flock", controlled_flock):
                    state = y.execute(p, ledger, Counted(release), lambda: {}, now=NOW, quota_limit=LIMITS)["state"]
                queue.put((pause_creator, state))
            except Exception as exc:
                queue.put((pause_creator, type(exc).__name__ + ": " + str(exc)))
        children = [ctx.Process(target=worker, args=(flag,)) for flag in (True, False)]
        try:
            children[0].start()
            self.assertTrue(paused.wait(5))
            children[1].start()
            children[1].join(5)
            self.assertEqual(children[1].exitcode, 0)
            release_creator.set()
            children[0].join(5)
            self.assertEqual(children[0].exitcode, 0)
            states = dict(queue.get(timeout=3) for _ in children)
            self.assertEqual(calls.read_text().splitlines(), ["insert"])
            self.assertEqual(y.reconcile(ledger)["quota"]["2026-12-16:video_uploads"]["settled"], 1)
            self.assertEqual(states, {True: "verified", False: "verified"})
            self.assertFalse(list(self.root.glob("*.lock.init-*")))
            self.assertEqual(Path(str(ledger) + ".lock").stat().st_mode & 0o777, 0o600)
        finally:
            release_creator.set()
            for child in children:
                if child.pid is not None and child.is_alive(): child.terminate(); child.join(3)
            queue.close()


    def test_separate_processes_share_one_upload_and_quota(self):
        import multiprocessing
        ctx = multiprocessing.get_context("fork")
        barrier, queue = ctx.Barrier(2), ctx.Queue()
        calls = self.root / "actual_fake_inserts.txt"
        p, release, ledger = self.p, self.release, self.ledger
        class Counted(Fake):
            def __call__(inner, method, url, headers, body):
                if method == "POST" and urlsplit(url).path.endswith("/videos"):
                    with calls.open("a") as f: f.write("insert\n")
                return super().__call__(method, url, headers, body)
        def worker():
            try:
                barrier.wait(timeout=5)
                queue.put(y.execute(p, ledger, Counted(release), lambda: {}, now=NOW, quota_limit=LIMITS)["state"])
            except Exception as exc:
                queue.put(type(exc).__name__)
        children = [ctx.Process(target=worker) for _ in range(2)]
        try:
            for c in children: c.start()
            for c in children: c.join(10)
            self.assertEqual([c.exitcode for c in children], [0, 0])
            self.assertEqual([queue.get(timeout=3) for _ in children], ["verified", "verified"])
            self.assertEqual(calls.read_text().splitlines(), ["insert"])
            self.assertEqual(y.reconcile(ledger)["quota"]["2026-12-16:video_uploads"]["settled"], 1)
        finally:
            for c in children:
                if c.is_alive(): c.terminate(); c.join(3)
            queue.close()

    def test_naked_acceptance_and_replaced_legal_plan_refuse_before_effects(self):
        naked = deepcopy(self.release); naked.pop('publication')
        with self.assertRaises(y.Refused): y.plan(naked)
        altered = self.p.publication
        altered['publication']['package_sha256'] = 'f' * 64
        with self.assertRaises(y.Refused):
            y.execute(replace(self.p, publication_json=y._canonical(altered)), self.ledger,
                      self.fake, self.auth, now=NOW, quota_limit=LIMITS)
        self.assertEqual(self.fake.calls, [])
        self.assertFalse(self.ledger.exists())

    def test_missing_revoked_or_exceptional_canonical_api_blocks_plan_and_execute(self):
        for api in (None, lambda *a, **kw: {'ok': False, 'verdict': 'HOLD'},
                    lambda *a, **kw: (_ for _ in ()).throw(RuntimeError(AUTH_CANARY))):
            with patch.object(releasegate, 'verify_publication', api):
                with self.assertRaises(y.Refused): y.plan(self.release)
                with self.assertRaises(y.Refused) as caught: self.run_upload()
                self.assertNotIn(AUTH_CANARY, str(caught.exception))
        self.assertEqual(self.fake.calls, [])
        self.assertFalse(self.ledger.exists())

    def test_metadata_destination_and_package_context_are_not_replaceable(self):
        for name, value in (('title', 'Unreviewed'), ('description', 'Unreviewed'), ('containsSyntheticMedia', False)):
            request = deepcopy(self.release); request['metadata'][name] = value
            with self.subTest(name=name), self.assertRaises(y.Refused): y.plan(request)
        request = deepcopy(self.release); request['channel_id'] = 'another_channel'
        with self.assertRaises(y.Refused): y.plan(request)
        self.assertEqual(self.fake.calls, [])

    def test_revocation_while_waiting_for_journal_lock_blocks_quota_and_transport(self):
        from contextlib import contextmanager
        original = y._Journal.locked
        @contextmanager
        def revoked_after_lock(journal, *args, **kwargs):
            with original(journal, *args, **kwargs) as locked:
                with patch.object(releasegate, 'verify_publication', return_value={'ok': False, 'verdict': 'HOLD'}):
                    yield locked
        with patch.object(y._Journal, 'locked', revoked_after_lock):
            with self.assertRaises(y.Refused): self.run_upload()
        self.assertEqual(self.fake.calls, [])
        self.assertFalse(self.ledger.exists())

    def test_unreviewed_attachment_or_caption_language_never_sends(self):
        self.run_upload(); count = len(self.fake.calls)
        picture = self.root / 'different.png'; picture.write_bytes(b'\x89PNG\r\n\x1a\nwrong')
        with self.assertRaises(y.Refused):
            y.set_thumbnail(self.p, self.ledger, picture, self.fake, self.auth,
                            sha256=sha256(picture.read_bytes()).hexdigest(), now=NOW, quota_limit=LIMITS)
        caption = self.root / 'captions.srt'; caption.write_text('1\n00:00:00,000 --> 00:00:01,000\nHello\n')
        with self.assertRaises(y.Refused):
            y.insert_caption(self.p, self.ledger, caption, self.fake, self.auth,
                             sha256=sha256(caption.read_bytes()).hexdigest(), language='bn', name='Bengali',
                             now=NOW, quota_limit=LIMITS)
        self.assertEqual(len(self.fake.calls), count)

    def test_revocation_before_ready_transition_does_not_mark_verified(self):
        eligible = [True]
        def canonical(*args, **kwargs):
            return publication_fixture(*args, **kwargs) if eligible[0] else {'ok': False, 'verdict': 'HOLD'}
        original = self.fake.__class__.__call__
        class Revoking(Fake):
            def __call__(inner, method, url, headers, body):
                result = original(self.fake, method, url, headers, body)
                if method == 'GET' and urlsplit(url).path.endswith('/videos'): eligible[0] = False
                return result
        with patch.object(releasegate, 'verify_publication', canonical):
            with self.assertRaises(y.Refused):
                y.execute(self.p, self.ledger, Revoking(self.release), self.auth, now=NOW, quota_limit=LIMITS)
        self.assertNotIn('verified', [row['state'] for row in self.rows()])

    def test_unavailable_or_invalid_checkpoint_factory_blocks_all_effects(self):
        for factory in (None, lambda *a, **kw: None, lambda *a, **kw: lambda: False):
            with patch.object(releasegate, 'publication_guard', factory):
                with self.assertRaises(y.Refused): self.run_upload()
        self.assertEqual(self.fake.calls, [])
        self.assertFalse(self.ledger.exists())

    def test_claim_or_policy_mutation_between_chunks_stops_before_next_request(self):
        original = Fake.__call__
        for evidence in (self.claim_log, self.policy_evidence):
            with self.subTest(evidence=evidence.name):
                ledger = self.root / (evidence.name + '.journal.jsonl')
                transport = Fake(self.release)
                class Mutating(Fake):
                    def __call__(inner, method, url, headers, body):
                        answer = original(transport, method, url, headers, body)
                        if method == 'PUT': evidence.write_text('control changed after first chunk')
                        return answer
                with self.assertRaises(y.Refused):
                    y.execute(self.p, ledger, Mutating(self.release), self.auth,
                              now=NOW, quota_limit=LIMITS, chunk_size=256 * 1024)
                self.assertEqual(sum(c[0] == 'PUT' for c in transport.calls), 1)
                self.assertEqual(transport.inserts, 1)
                rows = [json.loads(line) for line in ledger.read_text().splitlines()]
                self.assertTrue(any(r.get('event') == 'quota_settled' and r['quota']['units'] == 0 for r in rows))
                self.assertNotIn('verified', [r['state'] for r in rows])

    def test_checkpoint_expiry_between_chunks_stops_without_rehash_or_retry(self):
        original = Fake.__call__
        transport = Fake(self.release)
        class Expiring(Fake):
            def __call__(inner, method, url, headers, body):
                answer = original(transport, method, url, headers, body)
                if method == 'PUT': self.guard_clock[0] = self.guard_expiry[0]
                return answer
        with self.assertRaises(y.Refused):
            y.execute(self.p, self.ledger, Expiring(self.release), self.auth,
                      now=NOW, quota_limit=LIMITS, chunk_size=256 * 1024)
        self.assertEqual(sum(c[0] == 'PUT' for c in transport.calls), 1)
        self.assertEqual(transport.inserts, 1)

    def test_guard_after_auth_blocks_transport_and_guard_has_no_per_chunk_full_verify(self):
        count = [0]
        def auth():
            count[0] += 1
            if count[0] == 2: self.claim_log.write_text('claim arrived during credential lookup')
            return {}
        with self.assertRaises(y.Refused):
            y.execute(self.p, self.ledger, self.fake, auth, now=NOW, quota_limit=LIMITS)
        self.assertEqual(self.fake.inserts, 0)
        self.assertEqual(len(self.fake.calls), 1)  # channels only; insert was never sent

    def test_full_verifier_count_does_not_grow_per_chunk(self):
        canonical_calls, at_chunks = [], []
        original = Fake.__call__
        def canonical(*args, **kwargs):
            canonical_calls.append(1)
            return publication_fixture(*args, **kwargs)
        class Counted(Fake):
            def __call__(inner, method, url, headers, body):
                if method == 'PUT': at_chunks.append(len(canonical_calls))
                return original(self.fake, method, url, headers, body)
        with patch.object(releasegate, 'verify_publication', canonical):
            result = y.execute(self.p, self.ledger, Counted(self.release), self.auth,
                               now=NOW, quota_limit=LIMITS, chunk_size=256 * 1024)
        self.assertEqual(result['state'], 'verified')
        self.assertEqual(len(at_chunks), 3)
        self.assertEqual(len(set(at_chunks)), 1)
