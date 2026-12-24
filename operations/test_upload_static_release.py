import hashlib
import io
import json
import tempfile
import urllib.error
from contextlib import redirect_stdout
from pathlib import Path

from django.test import SimpleTestCase

from operations import upload_static_release as release

BODY = b"body{color:#000}"
CACHE = "public, max-age=31536000, immutable"


class UploadStaticReleaseTests(SimpleTestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.tree = Path(folder.name)
        (self.tree / "collected").mkdir()
        (self.tree / "collected" / "a.css").write_bytes(BODY)
        asset = {"path": "a.css", "sha256": hashlib.sha256(BODY).hexdigest(), "bytes": len(BODY), "content_type": "text/css"}
        (self.tree / "manifest.json").write_text(json.dumps({"release_id": "r1", "assets": [asset]}))
        self.sent, self.served, self.put_status = [], {"Content-Type": "text/css", "Cache-Control": CACHE}, None

    def call(self, url, method="GET", data=None, headers=None):
        self.sent.append((method, url, data, headers or {}))
        if url.endswith("/accounts"):
            return json.dumps({"result": [{"id": "acct"}]}).encode(), {}
        if method == "PUT":
            if self.put_status:
                raise urllib.error.HTTPError(url, self.put_status, "refused", {}, io.BytesIO(b"refused"))
            return b"{}", {}
        return BODY, self.served

    def run_release(self):
        out = io.StringIO()
        with redirect_stdout(out):
            code = release.main(str(self.tree), "https://assets.example.test/", self.call)
        return code, out.getvalue()

    def test_a_file_is_only_ever_created_and_then_checked_on_the_public_host(self):
        code, out = self.run_release()
        self.assertEqual(code, 0, out)
        [(_, url, data, headers)] = [sent for sent in self.sent if sent[0] == "PUT"]
        self.assertTrue(url.endswith("/reo-earnalism-maison-public/objects/static/r1/a.css"), url)
        self.assertEqual((data, headers["If-None-Match"], headers["Cache-Control"], headers["Content-Type"]), (BODY, "*", CACHE, "text/css"))
        self.assertEqual(self.sent[-1][1], "https://assets.example.test/static/r1/a.css")
        self.assertIn("verified 1 of 1", out)

    def test_a_file_already_there_is_kept_and_still_checked(self):
        self.put_status = 412
        code, out = self.run_release()
        self.assertEqual(code, 0, out)
        self.assertIn("created 0 existing 1 errors 0", out)
        self.assertIn("verified 1 of 1", out)

    def test_a_refused_upload_fails_the_release(self):
        self.put_status = 403
        code, out = self.run_release()
        self.assertEqual(code, 1, out)
        self.assertIn("error 403 a.css", out)

    def test_a_file_served_wrong_fails_the_release(self):
        self.served = {"Content-Type": "text/plain", "Cache-Control": CACHE}
        code, out = self.run_release()
        self.assertEqual(code, 1, out)
        self.assertIn("a.css: ['type']", out)
