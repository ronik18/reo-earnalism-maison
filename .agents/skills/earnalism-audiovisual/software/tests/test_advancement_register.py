"""The advancement register (references/advancement-register.json) is the auditable record of what was adopted, tried,
deferred and rejected on 16 Dec 2026. These tests hold its shape, so a later edit cannot leave a row without its reason,
its test or its reopening condition, or point at a file that is not there."""
import json
import unittest
from pathlib import Path

SKILL = Path(__file__).resolve().parents[2]
REPO = SKILL.parents[1]
CLASSES = ("ADOPT", "EXPERIMENT", "DEFER", "REJECT")
STATUSES = ("VERIFIED IN REAL PRODUCTION", "VERIFIED THROUGH SEPARATE TESTING", "IMPLEMENTED — VALIDATION PENDING",
            "PARTIALLY VERIFIED", "FAILED", "NOT EXERCISED", "BLOCKED")


class RegisterTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.doc = json.loads((SKILL / "references" / "advancement-register.json").read_text(encoding="utf-8"))
        cls.rows = cls.doc["rows"]

    def test_schema_and_the_fourteen_criteria(self):
        self.assertEqual(self.doc["schema"], "eav.advancement-register/1")
        self.assertEqual(len(self.doc["criteria"]), 14)

    def test_every_row_is_classified_with_a_reason_and_evidence(self):
        ids = [r["id"] for r in self.rows]
        self.assertEqual(len(ids), len(set(ids)))
        for r in self.rows:
            with self.subTest(row=r["id"]):
                self.assertIn(r["class"], CLASSES)
                for key in ("proposal", "source", "reason", "evidence"):
                    self.assertTrue(str(r.get(key) or "").strip(), key)
                self.assertIsInstance(r["owner_decision"], bool)

    def test_every_class_is_present(self):
        self.assertEqual({r["class"] for r in self.rows}, set(CLASSES))

    def test_an_adopted_or_tried_row_has_a_status_and_a_test(self):
        for r in self.rows:
            if r["class"] in ("ADOPT", "EXPERIMENT"):
                with self.subTest(row=r["id"]):
                    self.assertIn(r["status"], STATUSES)
                    self.assertTrue(str(r.get("test") or "").strip(), "the test that keeps or kills it")

    def test_an_experiment_is_never_recorded_as_verified_in_production(self):
        for r in self.rows:
            if r["class"] == "EXPERIMENT":
                with self.subTest(row=r["id"]):
                    self.assertNotEqual(r["status"], "VERIFIED IN REAL PRODUCTION")

    def test_a_deferred_row_says_what_reopens_it(self):
        for r in self.rows:
            if r["class"] == "DEFER":
                with self.subTest(row=r["id"]):
                    self.assertTrue(str(r.get("test") or "").strip(), "the condition that reopens it")

    def test_a_score_row_has_one_score_per_criterion(self):
        for r in self.rows:
            if r.get("scores") is not None:
                with self.subTest(row=r["id"]):
                    self.assertEqual(len(r["scores"]), 14)
                    self.assertTrue(all(s in (0, 1, 2) for s in r["scores"]))

    def test_the_files_a_row_names_exist(self):
        for r in self.rows:
            for where in r.get("where") or []:
                path = where.split(" (")[0]
                with self.subTest(row=r["id"], path=path):
                    self.assertTrue((SKILL / path).exists() or (REPO / path).exists(), path)

    def test_the_disagreements_are_kept(self):
        self.assertTrue(self.doc.get("disagreements_kept"))


if __name__ == "__main__":
    unittest.main()
