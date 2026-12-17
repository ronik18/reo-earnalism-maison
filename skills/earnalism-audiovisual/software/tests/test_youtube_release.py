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
from urllib.parse import urlsplit
from eav import youtube_release as y

NOW = datetime(2026, 12, 17, 5, tzinfo=timezone.utc)
LIMITS = {"general": 10000, "video_uploads": 100}
AUTH_CANARY = "test-auth-canary-never-persist"
SESSION = "https://www.googleapis.com/upload/youtube/v3/videos?upload_id=test-session-canary"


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
        self.p = y.plan(self.release)
        self.fake = Fake(self.release)
        self.ledger = self.root / "ledger.jsonl"
        self.auth = lambda: {"Authorization": AUTH_CANARY}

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
        y.plan(r)  # opened reference says characters, not UTF-8 bytes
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
            y.execute(y.plan(other), self.ledger, f, self.auth, now=NOW, quota_limit=limits)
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
        self.p = y.plan(fixed); fake.release = fixed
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
