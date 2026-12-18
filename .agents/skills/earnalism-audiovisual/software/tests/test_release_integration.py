"""The release record (WS-D) with the real release gate (WS-A3): a synthetic accepted title, never real certification."""
import json
import unittest

from eav import release_record, releasegate as rg
from tests import test_release_record as wsd      # the module, so its test class is not collected a second time here
from tests.test_releasegate import Title, sha


class RealGateTests(unittest.TestCase):
    decision_doc = wsd.RecordTests.decision_doc       # the fixture writes its own stand-in decision; unused here

    def setUp(self):
        wsd.RecordTests.setUp(self)                       # a frozen contract and an ACCEPTED v1 under self.root
        (self.root / "contracts").mkdir()
        (self.root / "contracts" / "publication-policy.json").write_text(json.dumps({"whitelist": ["IN", "US"]}))
        t = Title.__new__(Title)                      # the complete rights records of the gate's own tests
        t.root = self.root
        t.write("script.md", "The script.\n")
        t.write("rights/pages/nasa.html", "licence page")
        t.write("rights/review.md", "review")
        ok = {"status": "PASS", "by": "an independent reader", "at": "t", "evidence": ["rights/review.md"], "open": []}
        t.clearance = {"schema": rg.CLEARANCE_SCHEMA, "script": {"path": "script.md", "sha256": sha(b"The script.\n")},
                       **{name: dict(ok) for name in rg.CLEARANCE_DECISIONS}}
        t.assets = {"schema": rg.ASSETS_SCHEMA, "none_used": {"sound": "none", "music": "none"},
                    "assets": [t.asset("day-map", "data"), t.asset("narrator", "voice", ai_generated=True, origin="ai_generated", ownership_claim="licensed_use")]}
        t.disclosure = {"schema": rg.DISCLOSURE_SCHEMA, "synthetic_voice": True, "synthetic_or_altered_picture": "rendered",
                        "platform_label": "required", "description_credits": [], "on_screen_credits": []}
        t.narration = {"schema": rg.NARRATION_SCHEMA, "script": {"path": "script.md", "sha256": sha(b"The script.\n")},
                       "recognisers": ["a", "b"], "differences_heard_by_both": 0, "takes": [{"sha256": "a" * 64}],
                       "hearing": {"status": "PASS", "kind": "listener", "by": "x", "at": "t"}}
        t.save()
        self.t = t

    def build(self):
        rel = rg.decision_path(self.root, self.sha).relative_to(self.root).as_posix()
        return release_record.build(self.root, "v1", "UC1234567890123456789012", self.meta, decision_path=rel,
                                    repo_root=self.root)

    def test_a_real_pass_gives_a_plan_and_the_record_carries_the_decision_hash(self):
        doc = rg.decide(self.root, self.film, repo_root=self.root, now="2026-12-17T12:00Z")
        self.assertEqual(doc["verdict"], "PASS", [g for g in doc["gates"] if g["status"] != "PASS"])
        record = self.build()
        self.assertEqual(record["decision_sha256"], doc["decision_sha256"])
        self.assertTrue(release_record.plan(record).release_key)

    def test_a_real_hold_and_a_stale_pass_are_refused(self):
        self.t.narration["hearing"] = {"status": "HOLD"}
        self.t.save()
        self.assertEqual(rg.decide(self.root, self.film, repo_root=self.root)["verdict"], "HOLD")
        with self.assertRaises(release_record.Refused):
            self.build()
        self.t.narration["hearing"] = {"status": "PASS", "kind": "listener", "by": "x", "at": "t"}
        self.t.save()
        rg.decide(self.root, self.film, repo_root=self.root)
        record = self.build()
        self.t.write("rights/review.md", "edited after the decision")
        with self.assertRaises(release_record.Refused):
            release_record.plan(record)


if __name__ == "__main__":
    unittest.main()
