"""Real eleven gates and publication binding; all fixtures are synthetic, not actual clearance."""
from copy import deepcopy
from types import SimpleNamespace
import unittest
import json
from unittest.mock import patch

from eav import release_record, releasegate as rg
from tests import test_release_record as wsd
from tests.test_publication_contract import install_contract, NOW
from tests.test_releasegate import wording_read_done


class RealGateTests(unittest.TestCase):
    decision_doc = wsd.RecordTests.decision_doc

    def setUp(self):
        # This borrowed fixture creates real frozen PROVE records. It deliberately
        # installs no canonical-verifier double for a different test class.
        wsd.RecordTests.setUp(self)
        (self.root / "contracts").mkdir()
        (self.root / "contracts/publication-policy.json").write_text(json.dumps({"whitelist": ["IN", "US", "GB", "SG", "PH", "TH"]}))
        self.channel = "UC1234567890123456789012"
        self.t = SimpleNamespace(root=self.root, repo=self.root, film=self.film)
        self.fixture = install_contract(self.t, self.meta, self.channel, film_path=self.film)
        self.policy = patch.object(rg, "_TRUSTED_REPO", self.root.resolve())
        self.policy.start(); self.addCleanup(self.policy.stop)
        read = wording_read_done(); read.start(); self.addCleanup(read.stop)    # rules 14; test_releasegate.WordingReadTests

    def decide(self):
        return rg.decide(self.root, self.film, repo_root=self.root, now=NOW.isoformat())

    def build(self):
        rel = rg.decision_path(self.root, self.sha).relative_to(self.root).as_posix()
        return release_record.build(self.root, "v1", self.channel, self.meta, decision_path=rel,
                                    repo_root=self.root, now=NOW)

    def test_a_real_pass_gives_a_plan_and_binds_all_final_artifacts(self):
        doc = self.decide()
        self.assertEqual(doc["verdict"], "PASS", [g for g in doc["gates"] if g["status"] != "PASS"])
        record = self.build()
        self.assertEqual(record["decision_sha256"], doc["decision_sha256"])
        self.assertEqual(len(record["request"]["publication"]["publication"]["artifacts"]), 6)
        self.assertTrue(release_record.plan(record, now=NOW).release_key)

    def test_a_real_hold_and_a_stale_pass_are_refused(self):
        hearing = deepcopy(self.fixture.narration["hearing"])
        self.fixture.narration["hearing"] = {"status": "HOLD"}
        self.fixture.save()
        self.assertEqual(self.decide()["verdict"], "HOLD")
        with self.assertRaises(release_record.Refused): self.build()
        self.fixture.narration["hearing"] = hearing
        self.fixture.save()
        self.assertEqual(self.decide()["verdict"], "PASS")
        record = self.build()
        self.ev.write_text("changed accepted review evidence")
        with self.assertRaises(release_record.Refused): release_record.plan(record, now=NOW)

    def test_missing_publication_contract_does_not_inherit_legacy_pass(self):
        (self.root / "rights/publication-contract.json").unlink()
        self.assertEqual(self.decide()["verdict"], "HOLD")
        with self.assertRaises(release_record.Refused): self.build()

    def test_actual_upload_payload_and_account_must_match_review(self):
        self.assertEqual(self.decide()["verdict"], "PASS")
        self.meta["containsSyntheticMedia"] = False
        with self.assertRaises(release_record.Refused): self.build()
        self.meta["containsSyntheticMedia"] = True
        self.channel = "another_account"
        with self.assertRaises(release_record.Refused): self.build()

    def test_existing_cli_route_exports_only_the_current_exact_package(self):
        import argparse
        import contextlib
        import io
        from datetime import datetime as RealDatetime
        parser=argparse.ArgumentParser(); rg.add_parsers(parser.add_subparsers(dest='command'))
        payload=self.root/'actual-payload.json'; payload.write_text(json.dumps(self.meta))
        self.assertEqual(self.decide()['verdict'],'PASS')
        class Frozen(RealDatetime):
            @classmethod
            def now(cls,tz=None): return cls.fromtimestamp(NOW.timestamp(),tz or NOW.tzinfo)
        args=parser.parse_args(['release-gate','--title-root',str(self.root),'--film',str(self.film),
            '--verify','--metadata',str(payload),'--account-id',self.channel,'--export-package'])
        with patch.object(rg,'datetime',Frozen), contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(rg.cmd(args),0)
        packages=list((self.root/'release').glob('package-*.json'))
        self.assertEqual(len(packages),1)
        self.assertEqual(json.loads(packages[0].read_text())['status'],'READY_FOR_OWNER_RELEASE')
        before=packages[0].read_bytes()
        self.meta['description']='Unreviewed replacement'; payload.write_text(json.dumps(self.meta))
        with patch.object(rg,'datetime',Frozen), contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(rg.cmd(args),1)
        self.assertEqual(packages[0].read_bytes(),before)

    def test_cli_cannot_export_without_exact_payload_and_account(self):
        import argparse
        import contextlib
        import io
        parser=argparse.ArgumentParser(); rg.add_parsers(parser.add_subparsers(dest='command'))
        args=parser.parse_args(['release-gate','--title-root',str(self.root),'--film',str(self.film),'--export-package'])
        with contextlib.redirect_stdout(io.StringIO()): self.assertEqual(rg.cmd(args),2)
        self.assertFalse(list((self.root/'release').glob('package-*.json')))


if __name__ == "__main__":
    unittest.main()
