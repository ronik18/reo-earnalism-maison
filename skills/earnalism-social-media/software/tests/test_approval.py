"""Approval record: bound to the exact posts.json bytes; refuses to overwrite."""
import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from esm import approval, cli


def batch():
    d = Path(tempfile.mkdtemp())
    (d / "posts.json").write_text('{"posts": []}\n', encoding="utf-8")
    return d


class ApprovalTests(unittest.TestCase):
    def test_approve_writes_record_and_check_passes(self):
        d = batch()
        self.assertEqual(cli.main(["approve", "--batch", str(d), "--by", "Owner", "--note", "Looks good, go"]), 0)
        doc = json.loads((d / "approval.json").read_text(encoding="utf-8"))
        self.assertEqual(doc["schema"], "earnalism.social_approval.v1")
        self.assertEqual(doc["posts_sha256"], hashlib.sha256((d / "posts.json").read_bytes()).hexdigest())
        self.assertEqual((doc["approved_by"], doc["note"]), ("Owner", "Looks good, go"))
        self.assertRegex(doc["approved_at"], r"^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ$")
        self.assertEqual(cli.main(["check-approval", "--batch", str(d)]), 0)

    def test_second_approve_refused(self):
        d = batch()
        args = ["approve", "--batch", str(d), "--by", "Owner", "--note", "ok"]
        self.assertEqual(cli.main(args), 0)
        self.assertEqual(cli.main(args), 2)

    def test_changed_posts_or_missing_approval_fail_check(self):
        d = batch()
        self.assertEqual(cli.main(["check-approval", "--batch", str(d)]), 2)
        cli.main(["approve", "--batch", str(d), "--by", "Owner", "--note", "ok"])
        (d / "posts.json").write_text('{"posts": [1]}\n', encoding="utf-8")
        self.assertEqual(cli.main(["check-approval", "--batch", str(d)]), 2)

    def test_missing_posts_and_empty_note_refused(self):
        self.assertEqual(cli.main(["approve", "--batch", str(Path(tempfile.mkdtemp())), "--by", "O", "--note", "ok"]), 2)
        self.assertEqual(cli.main(["approve", "--batch", str(batch()), "--by", "O", "--note", " "]), 2)

    def test_malformed_approval_fails_check(self):
        d = batch()
        (d / "approval.json").write_text("{}", encoding="utf-8")
        self.assertEqual(cli.main(["check-approval", "--batch", str(d)]), 2)
        (d / "approval.json").write_text("nope", encoding="utf-8")
        self.assertEqual(approval.check(d), "approval.json is not JSON")


if __name__ == "__main__":
    unittest.main()
