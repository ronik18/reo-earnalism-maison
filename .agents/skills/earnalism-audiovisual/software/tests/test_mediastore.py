"""The media store (12 Dec 2026): production media in the private R2 bucket by sha256, git keeps the
.media.json manifests. media-push / media-pull / media-check against a fake Cloudflare API opener
(no network) in a throwaway git checkout, and modal-request / modal-inputs for a job's inputs.zip."""
import hashlib
import json
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from eav import mediastore, modal_requests
from tests import test_modal_requests as _requests  # not imported by name: pytest would collect it again
from tests.test_modal_requests import FakeR2
from tests.test_modal_run import run

GITIGNORE = """\
# eav media store: BEGIN
production/**/*.wav
production/**/*.png
production/**/*.zip
!production/**/.media.json
# eav media store: END
production/**/.downloads/
"""


def _sha(b):
    return hashlib.sha256(b).hexdigest()


class MediaStoreTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.repo = Path(tmp.name).resolve()
        self.git("init", "-q")
        (self.repo / ".gitignore").write_text(GITIGNORE)
        self.root = self.repo / "production" / "audiovisual" / "t"
        self.write("music/old.wav", b"tracked wav")
        self.git("add", "-f", ".gitignore", "production/audiovisual/t/music/old.wav")
        self.git("-c", "user.name=t", "-c", "user.email=t@example.invalid", "commit", "-qm", "base")
        self.write("film_clips/j1/clips/a.png", b"picture a")
        self.write("film_clips/j1/clips/b.png", b"picture a")       # same bytes: one object
        self.write("film_clips/j1/clips/a.motion.json", b"{}")       # not media: stays in git
        self.write("film_clips/j1/depth/d.wav", b"depth wav")
        self.write(".downloads/j1/x.wav", b"a download cache")       # an older rule keeps it out
        self.r2 = FakeR2(page_size=3)
        p = mock.patch.object(modal_requests, "default_opener", lambda: self.r2)
        p.start()
        self.addCleanup(p.stop)

    def git(self, *args):
        subprocess.run(["git", *args], cwd=self.repo, check=True, capture_output=True)

    def write(self, rel, body):
        p = self.root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(body)
        return p

    def push(self, *paths, tracked=False):
        rels = mediastore.candidates(self.repo, paths or [self.root], tracked=tracked)
        return rels, mediastore.push(self.repo, rels, mediastore.Bucket(), log=None)

    def test_scope_is_untracked_media_outside_the_older_rules(self):
        rels = mediastore.candidates(self.repo, [self.root])
        self.assertEqual(rels, ["production/audiovisual/t/film_clips/j1/clips/a.png",
                                "production/audiovisual/t/film_clips/j1/clips/b.png",
                                "production/audiovisual/t/film_clips/j1/depth/d.wav"])
        with_tracked = mediastore.candidates(self.repo, [self.root], tracked=True)
        self.assertIn("production/audiovisual/t/music/old.wav", with_tracked)
        with mock.patch.object(mediastore, "READ_FROM_GIT", ("production/audiovisual/t/music/*",)):
            self.assertNotIn("production/audiovisual/t/music/old.wav",
                             mediastore.candidates(self.repo, [self.root], tracked=True))

    def test_push_is_content_addressed_verified_and_idempotent(self):
        rels, stats = self.push()
        a = _sha(b"picture a")
        key_a = f"media/sha256/{a[:2]}/{a}.png"
        key_d = f"media/sha256/{_sha(b'depth wav')[:2]}/{_sha(b'depth wav')}.wav"
        self.assertEqual(sorted(self.r2.store), sorted([key_a, key_d]))
        self.assertEqual(self.r2.store[key_a], b"picture a")
        self.assertEqual((stats["files"], stats["uploaded"], stats["present"]), (3, 2, 1))
        self.assertIn("GET", [c[0] for c in self.r2.calls if c[1].endswith(a + ".png")])  # read back
        man = self.root / "film_clips" / "j1" / "clips" / ".media.json"
        data = json.loads(man.read_text())
        self.assertEqual(data, {"schema": "eav.media-manifest/1", "files": {
            "a.png": {"bytes": 9, "key": key_a, "sha256": a},
            "b.png": {"bytes": 9, "key": key_a, "sha256": a}}})
        first = man.read_bytes()
        self.r2.calls = []
        _, again = self.push()
        self.assertEqual((again["uploaded"], again["present"], again["manifests"]), (0, 3, 0))
        self.assertEqual([c[0] for c in self.r2.calls if c[0] != "GET" or "?" not in c[1]], [])  # lists only
        self.assertEqual(man.read_bytes(), first)  # the same files give the same bytes
        self.assertTrue((self.root / "film_clips" / "j1" / "clips" / "a.png").is_file())  # never deleted
        self.assertFalse((self.root / "music" / ".media.json").exists())  # tracked: untouched
        self.assertFalse((self.root / ".downloads" / "j1" / ".media.json").exists())

    def test_push_refuses_an_object_that_does_not_read_back(self):
        class Corrupting(FakeR2):
            def open(self, req, timeout=None):
                if req.get_method() == "PUT":
                    req.data = b"other bytes"
                return super().open(req, timeout)
        self.r2 = Corrupting()
        with self.assertRaises(mediastore.MediaError):
            self.push()
        self.assertFalse((self.root / "film_clips" / "j1" / "clips" / ".media.json").exists())

    def test_tracked_push_records_tracked_media(self):
        self.push(self.root / "music", tracked=True)
        entry = mediastore.read_manifest(self.root / "music")["old.wav"]
        self.assertEqual(self.r2.store[entry["key"]], b"tracked wav")

    def test_pull_restores_missing_and_changed_files_and_keeps_matching_ones(self):
        self.push()
        a = self.root / "film_clips" / "j1" / "clips" / "a.png"
        b = self.root / "film_clips" / "j1" / "clips" / "b.png"
        d = self.root / "film_clips" / "j1" / "depth" / "d.wav"
        a.unlink()
        d.write_bytes(b"edited locally")
        self.r2.calls = []
        stats = mediastore.pull(self.repo, [self.root], mediastore.Bucket(), log=None)
        self.assertEqual((stats["restored"], stats["kept"]), (2, 1))
        self.assertEqual((a.read_bytes(), b.read_bytes(), d.read_bytes()),
                         (b"picture a", b"picture a", b"depth wav"))
        self.assertEqual(len([c for c in self.r2.calls if c[0] == "GET"]), 2)  # b.png never fetched
        self.assertEqual(list(a.parent.glob(".*.eav-part")), [])

    def test_pull_refuses_an_object_with_another_sha256(self):
        self.push()
        a = self.root / "film_clips" / "j1" / "clips" / "a.png"
        a.unlink()
        self.r2.store[mediastore.read_manifest(a.parent)["a.png"]["key"]] = b"tampered"
        with self.assertRaises(mediastore.MediaError):
            mediastore.pull(self.repo, [a.parent], mediastore.Bucket(), log=None)
        self.assertFalse(a.exists())

    def test_check_flags_unrecorded_files_and_missing_objects(self):
        code, out = run("media-check", "--root", self.root)
        self.assertEqual(code, 1, out)
        self.assertIn("not in a manifest (run media-push): production/audiovisual/t/film_clips/j1/depth/d.wav", out)
        code, out = run("media-push", "--root", self.root)
        self.assertEqual(code, 0, out)
        self.assertIn("3 file(s)", out)
        self.r2.calls = []
        code, out = run("media-check", "--root", self.root)
        self.assertEqual(code, 0, out)
        self.assertIn("media-check: ok", out)
        self.assertEqual({c[0] for c in self.r2.calls}, {"GET"})
        self.assertTrue(all("?" in c[1] for c in self.r2.calls))  # list calls only, no download
        self.write("film_clips/j1/clips/c.png", b"new picture")
        del self.r2.store[mediastore.read_manifest(self.root / "film_clips" / "j1" / "depth")["d.wav"]["key"]]
        code, out = run("media-check", "--root", self.root)
        self.assertEqual(code, 1, out)
        self.assertIn("film_clips/j1/clips/c.png", out)
        self.assertIn("missing in R2", out)


class SplitFileTests(unittest.TestCase):
    """A file above PART_THRESHOLD is stored as part objects (tiny sizes here) and reassembled on pull."""
    BODY = b"".join(bytes([c]) * 256 for c in (1, 2, 3))  # 768 bytes, three different parts
    git, write, push = MediaStoreTests.git, MediaStoreTests.write, MediaStoreTests.push

    def setUp(self):
        MediaStoreTests.setUp(self)
        for name, value in (("PART_THRESHOLD", 300), ("PART_BYTES", 256)):
            p = mock.patch.object(mediastore, name, value)
            p.start()
            self.addCleanup(p.stop)
        self.big = self.write("film_clips/j1/clips/big.wav", self.BODY)
        self.folder = self.big.parent
        self.sha = _sha(self.BODY)
        self.whole = f"media/sha256/{self.sha[:2]}/{self.sha}.wav"
        self.keys = [f"{self.whole}.part-000{i}-of-0003" for i in (1, 2, 3)]

    def push_big(self):
        return self.push(self.big)[1]

    def test_split_push_stores_parts_and_records_them(self):
        stats = self.push_big()
        self.assertEqual(sorted(self.r2.store), self.keys)  # no whole object
        self.assertEqual(b"".join(self.r2.store[k] for k in self.keys), self.BODY)
        self.assertEqual([len(self.r2.store[k]) for k in self.keys], [256, 256, 256])
        self.assertEqual((stats["files"], stats["uploaded"], stats["parts_uploaded"], stats["split_files"]),
                         (1, 1, 3, 1))
        entry = mediastore.read_manifest(self.folder)["big.wav"]
        self.assertEqual((entry["sha256"], entry["bytes"], entry["key"]), (self.sha, 768, self.whole))
        self.assertEqual([p["bytes"] for p in entry["parts"]], [256, 256, 256])
        self.assertEqual(entry["parts"][0]["sha256"], _sha(self.BODY[:256]))
        again = self.push_big()
        self.assertEqual((again["parts_uploaded"], again["present"], again["manifests"]), (0, 1, 0))

    def test_uneven_last_part(self):
        body = self.BODY[:700]
        self.big.write_bytes(body)
        self.push_big()
        entry = mediastore.read_manifest(self.folder)["big.wav"]
        self.assertEqual([p["bytes"] for p in entry["parts"]], [256, 256, 188])

    def test_file_at_the_threshold_is_not_split(self):
        self.big.write_bytes(b"x" * 300)
        self.push_big()
        entry = mediastore.read_manifest(self.folder)["big.wav"]
        self.assertNotIn("parts", entry)
        self.assertEqual(self.r2.store[entry["key"]], b"x" * 300)
        self.big.write_bytes(b"y" * 301)
        self.push_big()
        self.assertIn("parts", mediastore.read_manifest(self.folder)["big.wav"])

    def test_push_resumes_after_a_failed_part(self):
        real = mediastore.Bucket.put
        calls = []

        def flaky(bucket, key, body, sha, verify="readback"):
            calls.append(key)
            if len(calls) == 3:
                raise mediastore.MediaError("connection reset")
            return real(bucket, key, body, sha, verify)
        with mock.patch.object(mediastore.Bucket, "put", flaky):
            with self.assertRaises(mediastore.MediaError):
                self.push_big()
        self.assertFalse((self.folder / ".media.json").exists())  # nothing recorded
        self.assertEqual(sorted(self.r2.store), self.keys[:2])
        stats = self.push_big()
        self.assertEqual(stats["parts_uploaded"], 1)
        self.assertEqual(sorted(self.r2.store), self.keys)
        self.assertIn("parts", mediastore.read_manifest(self.folder)["big.wav"])

    def test_a_part_with_the_wrong_size_is_uploaded_again(self):
        self.push_big()
        self.r2.store[self.keys[1]] = b"short"
        stats = self.push_big()
        self.assertEqual(stats["parts_uploaded"], 1)
        self.assertEqual(len(self.r2.store[self.keys[1]]), 256)

    def test_part_that_does_not_read_back_is_refused(self):
        class Corrupting(FakeR2):
            def open(self, req, timeout=None):
                if req.get_method() == "PUT" and ".part-0002" in req.full_url:
                    req.data = b"z" * len(req.data)
                return super().open(req, timeout)
        self.r2 = Corrupting()
        with self.assertRaises(mediastore.MediaError):
            self.push_big()
        self.assertFalse((self.folder / ".media.json").exists())

    def test_one_part_is_in_memory_at_a_time(self):
        sizes = []
        real = mediastore.Bucket.put

        def spy(bucket, key, body, sha, verify="readback"):
            sizes.append(len(body))
            return real(bucket, key, body, sha, verify)
        with mock.patch.object(mediastore.Bucket, "put", spy):
            self.push_big()
        self.assertEqual(sizes, [256, 256, 256])

    def test_pull_reassembles_and_verifies_the_whole_file(self):
        self.push_big()
        self.big.unlink()
        stats = mediastore.pull(self.repo, [self.folder], mediastore.Bucket(), log=None)
        self.assertEqual((stats["restored"], stats["bytes"]), (1, 768))
        self.assertEqual(self.big.read_bytes(), self.BODY)
        self.assertEqual(list(self.folder.glob(".*.eav-part")), [])
        kept = mediastore.pull(self.repo, [self.folder], mediastore.Bucket(), log=None)
        self.assertEqual(kept["restored"], 0)

    def test_pull_refuses_a_corrupted_part_and_leaves_nothing(self):
        self.push_big()
        self.big.unlink()
        self.r2.store[self.keys[1]] = b"q" * 256  # right size, wrong bytes
        with self.assertRaises(mediastore.MediaError):
            mediastore.pull(self.repo, [self.folder], mediastore.Bucket(), log=None)
        self.assertFalse(self.big.exists())
        self.assertEqual(list(self.folder.glob(".*.eav-part")), [])

    def test_pull_refuses_a_missing_part(self):
        self.push_big()
        self.big.unlink()
        del self.r2.store[self.keys[2]]
        with self.assertRaises((mediastore.MediaError, modal_requests.R2Error)):
            mediastore.pull(self.repo, [self.folder], mediastore.Bucket(), log=None)
        self.assertFalse(self.big.exists())
        self.assertEqual(list(self.folder.glob(".*.eav-part")), [])

    def test_pull_refuses_when_the_whole_hash_differs(self):
        self.push_big()
        self.big.unlink()
        man = self.folder / ".media.json"
        data = json.loads(man.read_text())
        parts = data["files"]["big.wav"]["parts"]
        parts[0], parts[1] = parts[1], parts[0]  # every part still matches its own hash
        k = self.keys
        self.r2.store[k[0]], self.r2.store[k[1]] = self.r2.store[k[1]], self.r2.store[k[0]]
        man.write_text(json.dumps(data))
        with self.assertRaises(mediastore.MediaError):
            mediastore.pull(self.repo, [self.folder], mediastore.Bucket(), log=None)
        self.assertFalse(self.big.exists())
        self.assertEqual(list(self.folder.glob(".*.eav-part")), [])

    def test_check_needs_every_part_and_not_the_whole_object(self):
        self.push_big()
        res = mediastore.check(self.repo, [self.folder], mediastore.Bucket())
        self.assertEqual(res["missing"], [])
        del self.r2.store[self.keys[1]]
        res = mediastore.check(self.repo, [self.folder], mediastore.Bucket())
        self.assertEqual(len(res["missing"]), 1)
        self.assertIn(".part-0002-of-0003", res["missing"][0])
        self.r2.store[self.keys[1]] = b"short"  # wrong size
        self.assertEqual(len(mediastore.check(self.repo, [self.folder], mediastore.Bucket())["missing"]), 1)

    def test_check_with_sha_reads_the_parts(self):
        self.push_big()
        self.r2.store[self.keys[0]] = b"w" * 256
        res = mediastore.check(self.repo, [self.folder], mediastore.Bucket(), verify_sha=True)
        self.assertEqual(len(res["missing"]), 1)
        self.assertIn("another sha256", res["missing"][0])
        self.assertEqual(mediastore.check(self.repo, [self.folder], mediastore.Bucket())["missing"], [])

    def test_cli_summary_mentions_parts_only_for_split_files(self):
        code, out = run("media-push", "--root", self.root)
        self.assertEqual(code, 0, out)
        self.assertIn("3 part(s) uploaded", out)
        code, out = run("media-check", "--root", self.root)
        self.assertEqual(code, 0, out)

    def test_old_manifest_without_parts_is_unchanged(self):
        self.push(self.root / "film_clips" / "j1" / "depth")
        man = self.root / "film_clips" / "j1" / "depth" / ".media.json"
        before = man.read_bytes()
        entry = mediastore.read_manifest(man.parent)["d.wav"]
        self.assertEqual(sorted(entry), ["bytes", "key", "sha256"])
        self.assertEqual(mediastore.check(self.repo, [man.parent], mediastore.Bucket())["missing"], [])
        self.push(self.root / "film_clips" / "j1" / "depth")
        self.assertEqual(man.read_bytes(), before)

    def test_malformed_parts_are_refused(self):
        self.push_big()
        man = self.folder / ".media.json"
        good = json.loads(man.read_text())
        parts = good["files"]["big.wav"]["parts"]
        for bad in ([], "x", [{"sha256": "nope", "bytes": 256}] * 3, [dict(parts[0], bytes=-1)],
                    parts[:2], [parts[0], parts[1], dict(parts[2], bytes=100)],
                    [dict(parts[0], bytes=True)] + parts[1:], [1, 2, 3]):
            data = json.loads(man.read_text())
            data["files"]["big.wav"]["parts"] = bad
            man.write_text(json.dumps(data))
            with self.assertRaises(mediastore.MediaError, msg=repr(bad)):
                mediastore.read_manifest(self.folder)

    def test_part_keys_have_a_prefix_and_sort(self):
        self.assertEqual(mediastore.key_prefix(self.keys[0]), f"media/sha256/{self.sha[:2]}/")
        self.assertEqual(sorted(self.keys), self.keys)
        with self.assertRaises(mediastore.MediaError):
            mediastore.part_key(self.whole, 4, 3)
        with self.assertRaises(mediastore.MediaError):
            mediastore.key_prefix(self.whole + ".part-1-of-3")


class ModalInputsTests(unittest.TestCase):
    """modal-request stores the job's inputs.zip and records it; the workflow's modal-inputs step
    fetches and verifies it; an older request (no inputs record) keeps the checkout's file."""
    MONTH = _requests.ModalRequestTests.MONTH
    TITLES = _requests.ModalRequestTests.TITLES
    setUp = _requests.ModalRequestTests.setUp
    modal_patch = _requests.ModalRequestTests.modal_patch
    ledger_bytes = _requests.ModalRequestTests.ledger_bytes
    req = _requests.ModalRequestTests.req

    def request(self):
        return run("modal-request", self.job_id, "--root", self.root, "--colab-units", 0)

    def test_modal_request_stores_and_records_inputs(self):
        zip_path = self.root / "jobs" / self.job_id / "inputs.zip"
        body = zip_path.read_bytes()
        code, out = self.request()
        self.assertEqual(code, 0, out)
        sha = _sha(body)
        key = f"media/sha256/{sha[:2]}/{sha}.zip"
        self.assertEqual(self.req()["inputs"], {"key": key, "sha256": sha, "bytes": len(body)})
        self.assertEqual(self.r2.store[key], body)
        self.assertEqual(mediastore.read_manifest(zip_path.parent)["inputs.zip"]["key"], key)

    def test_modal_request_stores_nothing_and_reserves_nothing_when_r2_fails(self):
        self.r2.deny.add("PUT")
        with mock.patch.object(modal_requests, "RETRY_DELAYS_S", ()):
            code, out = self.request()
        self.assertEqual(code, 2, out)
        self.assertIn("could not be stored in R2", out)
        self.assertFalse(self.req_path.exists())
        self.assertEqual(self.ledger.modal_rows(job_id=self.job_id), [])

    def test_modal_inputs_fetches_and_verifies_the_recorded_zip(self):
        self.assertEqual(self.request()[0], 0)
        zip_path = self.root / "jobs" / self.job_id / "inputs.zip"
        body = zip_path.read_bytes()
        zip_path.unlink()  # a fresh checkout: inputs.zip is gitignored
        code, out = run("modal-inputs", self.job_id, "--root", self.root)
        self.assertEqual(code, 0, out)
        self.assertIn("Inputs fetched", out)
        self.assertEqual(zip_path.read_bytes(), body)
        code, out = run("modal-inputs", self.job_id, "--root", self.root)
        self.assertIn("Inputs kept", out)

    def test_modal_inputs_refuses_the_request_when_the_object_differs(self):
        self.assertEqual(self.request()[0], 0)
        zip_path = self.root / "jobs" / self.job_id / "inputs.zip"
        zip_path.unlink()
        self.r2.store[self.req()["inputs"]["key"]] = b"not the zip"
        code, out = run("modal-inputs", self.job_id, "--root", self.root)
        self.assertEqual(code, 2, out)
        self.assertFalse(zip_path.exists())
        self.assertEqual(self.req()["status"], "refused")
        self.assertEqual([r["status"] for r in self.ledger.modal_rows(job_id=self.job_id)], [])

    def test_an_older_request_without_inputs_uses_the_checkout(self):
        self.assertEqual(self.request()[0], 0)
        data = self.req()
        del data["inputs"]
        self.req_path.write_text(json.dumps(data))
        self.r2.calls = []
        code, out = run("modal-inputs", self.job_id, "--root", self.root)
        self.assertEqual(code, 0, out)
        self.assertIn("uses the checkout's inputs.zip", out)
        self.assertEqual(self.r2.calls, [])
        self.assertTrue((self.root / "jobs" / self.job_id / "inputs.zip").is_file())

    def test_the_workflow_fetches_inputs_before_modal_with_only_the_r2_token(self):
        import yaml
        wf = yaml.safe_load(_requests.WORKFLOW.read_text(encoding="utf-8"))
        steps = wf["jobs"]["run"]["steps"]
        ids = [s.get("id") for s in steps]
        self.assertLess(ids.index("probe"), ids.index("inputs"))
        self.assertLess(ids.index("inputs"), ids.index("modal"))
        inputs = steps[ids.index("inputs")]
        self.assertEqual(inputs["if"], "steps.probe.outcome == 'success'")
        self.assertTrue(inputs["continue-on-error"])
        self.assertIn('modal-inputs "$JOB_ID" --root "$ROOT"', inputs["run"])
        self.assertEqual(set(inputs["env"]), {"CLOUDFLARE_R2_TOKEN", "ROOT"})
        self.assertEqual(steps[ids.index("modal")]["if"], "steps.inputs.outcome == 'success'")
        self.assertIn("inputs=${{ steps.inputs.outcome }}", steps[ids.index("unstarted")]["env"]["OUTCOMES"])


if __name__ == "__main__":
    unittest.main()
