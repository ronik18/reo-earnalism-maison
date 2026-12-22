"""Derived-record tests use synthetic acceptance fixtures, never actual AV certification."""
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from eav import prove, release_record as r, releasegate
from tests.test_youtube_release import publication_fixture

NOW = "2026-12-17T11:00:00Z"


class RecordTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name) / "fixture-title"      # a folder name can be a title id, so never a random one
        self.root.mkdir()
        self.film = self.root / "film.mp4"
        self.film.write_bytes(b"synthetic-film-fixture")
        self.sha = hashlib.sha256(self.film.read_bytes()).hexdigest()
        self.ev = self.root / "review.txt"
        self.ev.write_text("synthetic fixture review, not real acceptance")
        doc = prove.skeleton("fixture", "A synthetic fixture film for tests")
        doc.update(audience={"who": "adults"}, promise="test fixture", journey=["start", "end"],
                   requirements=[{"id": "R-fact", "area": "fact", "text": "fixture", "kind": "objective",
                                  "mandatory": True, "threshold": "zero", "procedure": "inspect fixture"}],
                   rejection_criteria=[{"id": "X-mark", "text": "fixture watermark"}],
                   scenes=[{"scene": "s001", "expectation": "fixture", "must_show": ["fixture"], "must_not_show": []}],
                   budget={"iterations_max": 3, "colab_cu_max": 100, "modal_usd_max": 10,
                           "hosted_credits_max": 0, "wall_hours_max": 24})
        p = prove.contract_path(self.root, 1)
        p.parent.mkdir(parents=True)
        p.write_text(json.dumps(doc))
        prove.freeze(self.root, 1, "fixture-writer", NOW)
        prove.register_version(self.root, "v1", self.sha, by="fixture-writer", film_path="film.mp4", duration_s=6,
                               manifest=["review.txt"], spend={k: 0 for k in prove.SPEND_KEYS}, now=NOW)
        for i, rid in enumerate(("R-fact", "X-mark")):
            prove.record_test(self.root, f"T-{i}", rid, "v1", "none", "none", "review.txt", "PASS", "fixture", now=NOW)
        for gate in prove.load_contract(self.root)["gates"]:
            prove.record_gate(self.root, gate["id"], "v1", True, "review.txt", "fixture",
                              owner_quote="Synthetic fixture owner quote" if gate["owner_only"] else None, now=NOW)
        prove.record_score(self.root, "v1", "independent-fixture", {d[0]: 9.5 for d in prove.DEFAULT_DIMENSIONS},
                           {"frames": 120, "audio_heard": True, "full_master": True, "not_inspected": []},
                           independent=True, now=NOW)
        self.meta = {"title": "Fixture", "description": "Fixture", "categoryId": "27", "defaultLanguage": "en",
                     "tags": ["fixture"], "privacyStatus": "private", "selfDeclaredMadeForKids": False,
                     "containsSyntheticMedia": True}
        self.decision = self.root / "decision.json"
        self.decision.write_text(json.dumps(self.decision_doc()))
        self.rights = self.root / "unit-rights-evidence.txt"
        self.rights.write_text("synthetic rights evidence, not legal acceptance")
        # Do not install a fake verifier when another test borrows this PROVE fixture.
        if isinstance(self, RecordTests):
            self.canonical = patch.object(releasegate, "verify_publication", self.verify_publication, create=True)
            self.canonical.start(); self.addCleanup(self.canonical.stop)

    def decision_doc(self):
        d = {"schema": "eav.release-decision/1", "verdict": "PASS",
             "film": {"path": "film.mp4", "sha256": self.sha}}
        d["decision_sha256"] = hashlib.sha256(r._canonical(d).encode()).hexdigest()
        return d

    def verify(self, path, film_path, repo_root=None):
        # Contract-shaped test double, not the eleven-gate production verifier.
        d = json.loads(path.read_text())
        actual = hashlib.sha256(Path(film_path).read_bytes()).hexdigest()
        digest = d.get("decision_sha256")
        body = {k: v for k, v in d.items() if k != "decision_sha256"}
        ok = (d.get("schema") == "eav.release-decision/1" and d.get("verdict") == "PASS"
              and (d.get("film") or {}).get("sha256") == actual
              and digest == hashlib.sha256(r._canonical(body).encode()).hexdigest())
        return {"ok": ok, "verdict": d.get("verdict"), "film_sha256": actual, "reasons": []}

    def build(self, **kw):
        args = dict(decision_path="decision.json")
        args.update(kw)
        return r.build(self.root, "v1", "channel_01", self.meta, **args)

    def verify_publication(self, path, film_path, metadata, channel_id=None, platform="youtube", repo_root=None, now=None):
        decision = self.verify(path, film_path, repo_root)
        out = publication_fixture(path, film_path, metadata, channel_id, platform, repo_root, now)
        out.update(decision)
        out["publication"]["package_sha256"] = hashlib.sha256(self.rights.read_bytes()).hexdigest()
        return out

    def test_the_fixture_folder_has_a_fixed_name(self):
        # other suites borrow this root, and its folder name is their title id: a random name could spell a hold word
        self.assertEqual(self.root.name, "fixture-title")

    def test_current_acceptance_derives_repeatable_private_plan(self):
        record = self.build()
        self.assertEqual(self.build(), record)
        plan = r.plan(record)
        self.assertEqual(plan.release_key, record["release_key"])
        self.assertEqual(record["request"]["metadata"]["privacyStatus"], "private")

    def test_no_decision_verifier_and_missing_decision_refused(self):
        for kw in ({"verify_decision": self.verify}, {"decision_path": None}, {"decision_path": "missing.json"}):
            with self.assertRaises(r.Refused): self.build(**kw)

    def test_hold_fail_wrong_master_and_wrong_schema_refused(self):
        for key, val in (("verdict", "HOLD"), ("verdict", "FAIL"), ("film", {"sha256": "0" * 64}), ("schema", "other")):
            d = self.decision_doc()
            d[key] = val
            self.decision.write_text(json.dumps(d))
            with self.assertRaises(r.Refused): self.build()

    def test_no_supplied_acceptance_bypass_and_fresh_verdict_required(self):
        record = self.build()
        prove.record_gate(self.root, "human", "v1", False, "review.txt", "fixture", owner_quote="Synthetic hold", now=NOW)
        with self.assertRaises(r.Refused): self.build()
        with self.assertRaises(r.Refused): r.plan(record)

    def test_changed_master_manifest_and_frozen_contract_each_hold(self):
        record = self.build()
        for path in (self.film, self.ev, prove.contract_path(self.root, 1)):
            old = path.read_bytes()
            path.write_bytes(old + b"changed")
            with self.assertRaises(r.Refused): r.plan(record)
            path.write_bytes(old)

    def test_ledger_and_decision_changes_make_record_stale(self):
        record = self.build()
        for path in (prove.tests_path(self.root), self.decision):
            old = path.read_bytes()
            path.write_bytes(old + b"\n")
            with self.assertRaises(r.Refused): r.plan(record)
            path.write_bytes(old)

    def test_tampered_record_and_public_metadata_refused(self):
        record = self.build()
        record["evidence"] = {}
        with self.assertRaises(r.Refused): r.plan(record)
        self.meta["privacyStatus"] = "public"
        with self.assertRaises(r.Refused): self.build()

    def test_evidence_symlink_escape_is_refused(self):
        with tempfile.TemporaryDirectory() as outside:
            p = Path(outside) / "evidence"
            p.write_text("fixture")
            self.ev.unlink()
            self.ev.symlink_to(p)
            with self.assertRaises(r.Refused): self.build()

    def test_decision_mutation_during_canonical_verification_is_refused(self):
        def mutate(path, film, metadata, **kw):
            got = self.verify_publication(path, film, metadata, **kw)
            path.write_text(path.read_text() + "\n")
            return got
        with patch.object(releasegate, "verify_publication", mutate):
            with self.assertRaises(r.Refused): self.build()

    def test_malformed_ledger_does_not_leak_internal_contents(self):
        prove.tests_path(self.root).write_text('["fixture-canary"]\n')
        with self.assertRaises(r.Refused) as caught: self.build()
        self.assertNotIn("fixture-canary", str(caught.exception))

    def test_canonical_exception_fails_closed_without_diagnostic_exposure(self):
        with patch.object(releasegate, "verify_publication", side_effect=RuntimeError("fixture-diagnostic-canary")):
            with self.assertRaises(r.Refused) as caught: self.build()
        self.assertNotIn("fixture-diagnostic-canary", str(caught.exception))

    def test_canonical_verifier_receives_exact_metadata_channel_master_and_clock(self):
        seen = []
        def checker(path, film, metadata, **kw):
            seen.append((path, film, metadata, kw))
            return self.verify_publication(path, film, metadata, **kw)
        with patch.object(releasegate, "verify_publication", checker):
            record = self.build(repo_root=self.root)
            r.plan(record)
        self.assertGreaterEqual(len(seen), 6)
        self.assertTrue(all(film == self.film.resolve() and metadata == self.meta and
                            kw['channel_id'] == 'channel_01' and kw['platform'] == 'youtube' and
                            Path(kw['repo_root']).resolve() == self.root.resolve() for _, film, metadata, kw in seen))
        self.assertEqual(record['decision_sha256'], self.decision_doc()['decision_sha256'])
        self.assertEqual(record['decision_file_sha256'], hashlib.sha256(self.decision.read_bytes()).hexdigest())

    def test_false_ok_wrong_master_and_non_boolean_ok_cannot_bypass(self):
        for ok, digest in ((False, self.sha), (1, self.sha), (True, '0' * 64)):
            def checker(path, film, metadata, **kw):
                out = self.verify_publication(path, film, metadata, **kw)
                out.update(ok=ok, film_sha256=digest)
                return out
            with patch.object(releasegate, 'verify_publication', checker):
                with self.assertRaises(r.Refused): self.build()

    def test_unavailable_canonical_api_and_arbitrary_callbacks_refuse(self):
        with patch.object(releasegate, 'verify_publication', None):
            with self.assertRaises(r.Refused): self.build()
        with self.assertRaises(r.Refused): self.build(verify_decision=lambda *a, **k: {'ok': True})
        record = self.build()
        with self.assertRaises(r.Refused): r.plan(record, verify_decision=self.verify_publication)

    def test_legal_change_after_first_verified_result_does_not_return_record(self):
        calls = []
        def change_after_verify(path, film, metadata, **kw):
            out = self.verify_publication(path, film, metadata, **kw)
            calls.append(1)
            if len(calls) == 1: self.rights.write_text('changed concurrently after verification')
            return out
        with patch.object(releasegate, 'verify_publication', change_after_verify):
            with self.assertRaises(r.Refused): self.build()
        self.assertGreaterEqual(len(calls), 2)


if __name__ == '__main__':
    unittest.main()
