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
