"""The release decision: fail closed, recomputed from the records, bound to the exact master (release-compliance.md).

The contract's own verdict is patched here (eav.prove has its own tests); every other gate reads real files."""
import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from eav import prove, releasegate as rg, publication_contract

ACTIVE = ["IN", "US", "GB", "SG", "PH", "TH"]


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


GENERATION = {"model": "org/music-model", "revision": "r" * 40, "weight_sha256": {"w.safetensors": "e" * 64},
              "seed": 7, "prompt": "a low drone", "steps": 60, "output_sha256": "b" * 64}
MODEL_MUSIC = {"ai_generated": True, "origin": "ai_generated", "ownership_claim": "owner_authorised_use",
               "generation_record": {"path": "rights/gen.json", "sha256": sha(json.dumps(GENERATION).encode())},
               "commercial_use_clause": "Apache-2.0 section 2 grants the right to use the model without a field limit.",
               "content_id": {"checked": True, "method": "fingerprint search", "result": "no_match", "at": "2026-12-18T04:00Z"},
               "monetisation": {"youtube": "no claim recorded", "instagram": "no claim recorded"},
               "attribution_reason": "the licence asks for none on audio", "restrictions": "none stated in the licence as read"}


class Title:
    """A title root inside a small repository, with records that give PASS on every gate."""

    def __init__(self, tmp):
        self.repo = Path(tmp)
        self.root = self.repo / "production" / "audiovisual" / "demo"
        (self.repo / "contracts").mkdir()
        self.put_repo("contracts/publication-policy.json", {"version": 1, "whitelist": ACTIVE})
        self.film = self.root / "film" / "master.mp4"
        self.film.parent.mkdir(parents=True)
        self.film.write_bytes(b"master bytes")
        self.write("script.md", "The script.\n")
        self.write("rights/pages/nasa.html", "licence page")
        self.write("rights/review.md", "review")
        self.write("rights/gen.json", json.dumps(GENERATION))
        self.write("voice/test-take.wav", "synthetic narration take")
        self.clearance = {"schema": rg.CLEARANCE_SCHEMA,
                          "script": {"path": "script.md", "sha256": sha(b"The script.\n")}}
        for name in rg.CLEARANCE_DECISIONS:
            self.clearance[name] = {"status": "PASS", "by": "an independent reader", "at": "2026-12-17T12:00Z",
                                    "evidence": ["rights/review.md"], "open": []}
        self.assets = {"schema": rg.ASSETS_SCHEMA, "none_used": {"sound": "no effects in this film"}, "assets": [
            self.asset("day-map", "data", attribution="Earth imagery rendered by Earnalism from NASA Blue Marble data."),
            self.asset("narrator", "voice", ai_generated=True, origin="ai_generated", ownership_claim="licensed_use"),
            self.asset("score", "music", **MODEL_MUSIC)]}
        self.disclosure = {"schema": rg.DISCLOSURE_SCHEMA, "synthetic_voice": True,
                           "synthetic_or_altered_picture": "rendered, not photographed",
                           "platform_label": {"required": True, "page": "rights/pages/nasa.html"},
                           "description_credits": ["Earth imagery rendered by Earnalism from NASA Blue Marble data."],
                           "synthetic_music_or_sound": True, "on_screen_credits": []}
        self.narration = {"schema": rg.NARRATION_SCHEMA, "script": {"path": "script.md", "sha256": sha(b"The script.\n")},
                          "recognisers": ["whisper-small.en", "parakeet-tdt-0.6b-v2"], "differences_heard_by_both": 0,
                          "takes": [{"id": "p01", "path": "voice/test-take.wav", "sha256": sha(b"synthetic narration take")}],
                          "hearing": {"status": "PASS", "kind": "listener", "by": "the owner", "at": "2026-12-17T12:00Z"}}
        self.save()

    def asset(self, ident, kind, **more):
        row = {"id": ident, "kind": kind, "used_in": ["all"], "source_url": "https://example.org/x", "sha256": "b" * 64,
               "licence": "terms read", "licence_evidence": {"path": "rights/pages/nasa.html", "sha256": sha(b"licence page")},
               "commercial_use": "yes", "regions": "all-active", "attribution": None, "ai_generated": False, "notes": ""}
        row.update(more)
        return row

    def write(self, rel, text):
        p = self.root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8")

    def put_repo(self, rel, doc):
        (self.repo / rel).write_text(json.dumps(doc), encoding="utf-8")

    def save(self):
        self.write("rights/script-clearance.json", json.dumps(self.clearance))
        self.write("rights/assets.json", json.dumps(self.assets))
        self.write("rights/disclosure.json", json.dumps(self.disclosure))
        self.write("voice/narration-verification.json", json.dumps(self.narration))


class Base(unittest.TestCase):
    verdict = "ACCEPTED"

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.t = Title(self.tmp.name)
        # Focused legacy-gate unit tests isolate the additional contract contributions.
        # Real coupled eleven-gate/package verification is exercised in test_release_integration.
        self.policy_root = mock.patch.object(rg, "_TRUSTED_REPO", self.t.repo)
        self.policy_root.start(); self.addCleanup(self.policy_root.stop)
        self.contract_checks = mock.patch.object(publication_contract, "evaluate", lambda *a, **k: {
            "gates": {g: {"status": "PASS", "open": [], "evidence": []} for g in rg.GATES}, "publication": {}})
        self.contract_checks.start(); self.addCleanup(self.contract_checks.stop)
        film_sha = sha(b"master bytes")
        for target, value in ((mock.patch.object(prove, "versions", lambda root: [{"version": "v1", "film_sha256": film_sha}]),
                               None),
                              (mock.patch.object(prove, "verdict", lambda root, v: {"verdict": self.verdict, "reasons": ["r"]}),
                               None)):
            target.start()
            self.addCleanup(target.stop)

    def decide(self, write=True):
        return rg.decide(self.t.root, self.t.film, now="2026-12-17T12:00Z", write=write)

    def gate(self, doc, gid):
        return next(g for g in doc["gates"] if g["id"] == gid)

    def verify(self):
        return rg.verify_decision(rg.decision_path(self.t.root, sha(b"master bytes")), self.t.film)


class DecideTests(Base):
    def test_complete_records_give_pass_with_eleven_gates_and_the_policy_regions(self):
        doc = self.decide()
        self.assertEqual(doc["verdict"], "PASS", [g for g in doc["gates"] if g["status"] != "PASS"])
        self.assertEqual([g["id"] for g in doc["gates"]], list(rg.GATES))
        self.assertEqual(doc["regions"], {c: "ELIGIBLE" for c in ACTIVE})
        self.assertIn("@repo/contracts/publication-policy.json", doc["evidence_sha256"])
        self.assertEqual(doc["decision_sha256"], rg.decision_sha256(doc))
        self.assertTrue(self.verify()["ok"])

    def test_an_empty_title_holds_on_every_gate_and_never_passes(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            (repo / "contracts").mkdir()
            (repo / "contracts/publication-policy.json").write_text(json.dumps({"whitelist": ACTIVE}))
            root = repo / "t"
            root.mkdir()
            (root / "m.mp4").write_bytes(b"x")
            doc = rg.decide(root, root / "m.mp4", now="2026-12-17T12:00Z")
        self.assertEqual(doc["verdict"], "HOLD")
        self.assertTrue(all(g["status"] == "HOLD" and g["open"] for g in doc["gates"] if g["id"] != "prove.verdict"))
        self.assertEqual(set(doc["regions"].values()), {"HELD"})

    def test_contract_verdicts_map_to_fail_and_hold(self):
        self.verdict = "REJECTED"
        self.assertEqual(self.decide(write=False)["verdict"], "FAIL")
        self.verdict = "ACCEPTANCE PENDING"
        doc = self.decide(write=False)
        self.assertEqual((doc["verdict"], self.gate(doc, "prove.verdict")["status"]), ("HOLD", "HOLD"))

    def test_owner_editorial_approval_never_passes_another_gate(self):
        for name in ("factual_verification", "originality", "ownership", "legal_release"):
            self.t.clearance[name] = {"status": "HOLD", "by": "x", "at": "t", "evidence": ["rights/review.md"],
                                      "open": ["not decided"]}
        self.t.save()
        doc = self.decide(write=False)
        self.assertEqual(doc["verdict"], "HOLD")
        for gid in ("script.facts", "script.originality", "script.ownership", "regions.eligibility"):
            self.assertEqual(self.gate(doc, gid)["status"], "HOLD", gid)
        self.assertEqual(set(doc["regions"].values()), {"HELD"})

    def test_a_pass_with_open_items_or_without_evidence_is_a_hold(self):
        self.t.clearance["originality"]["open"] = ["one passage close to its source"]
        self.t.clearance["ownership"]["evidence"] = ["rights/absent.md"]
        self.t.save()
        doc = self.decide(write=False)
        self.assertEqual(self.gate(doc, "script.originality")["status"], "HOLD")
        self.assertEqual(self.gate(doc, "script.ownership")["status"], "HOLD")

    def test_recorded_violations_fail(self):
        self.t.clearance["originality"] = {"status": "FAIL", "by": "x", "at": "t", "evidence": [], "open": ["copied"]}
        self.t.save()
        self.assertEqual(self.decide(write=False)["verdict"], "FAIL")
        self.t.clearance["originality"]["status"] = "PASS"
        self.t.clearance["originality"].update(evidence=["rights/review.md"], open=[])
        self.t.assets["assets"][0]["commercial_use"] = "no"
        self.t.save()
        doc = self.decide(write=False)
        self.assertEqual((doc["verdict"], self.gate(doc, "assets.rights")["status"]), ("FAIL", "FAIL"))
        self.assertEqual(set(doc["regions"].values()), {"BLOCKED"})

    def test_unverified_use_missing_kind_and_changed_licence_page_hold(self):
        self.t.assets["assets"][1]["commercial_use"] = "unverified"       # the voice
        self.t.assets["assets"] = [a for a in self.t.assets["assets"] if a["kind"] != "music"]   # no music row, not stated
        self.t.save()
        doc = self.decide(write=False)
        self.assertEqual(self.gate(doc, "voice.licence")["status"], "HOLD")
        self.assertEqual(self.gate(doc, "music.licence")["status"], "HOLD")
        self.assertEqual(self.gate(doc, "sound.licence")["status"], "PASS")   # stated as none used
        self.t.write("rights/pages/nasa.html", "another page")
        self.assertEqual(self.gate(self.decide(write=False), "assets.rights")["status"], "HOLD")

    def test_made_material_needs_its_generation_record_on_file_and_unchanged(self):
        # RG-02: a generation record is a file with a hash, not a truthy value
        row = self.t.assets["assets"][2]                  # the score
        del row["sha256"]
        for record in ("rights/does-not-exist.json", {"path": "rights/does-not-exist.json", "sha256": "d" * 64},
                       {"path": "../../../contracts/publication-policy.json", "sha256": "d" * 64},
                       {"path": "rights/gen.json"}, {"path": "rights/gen.json", "sha256": "d" * 64}, None, True):
            self.t.write("rights/gen.json", "{}")
            row["generation_record"] = record
            self.t.save()
            self.assertEqual(self.gate(self.decide(write=False), "music.licence")["status"], "HOLD", record)
        self.t.write("rights/gen.json", json.dumps(GENERATION))
        row["generation_record"] = MODEL_MUSIC["generation_record"]
        self.t.save()
        doc = self.decide()
        self.assertEqual(doc["verdict"], "PASS")
        self.assertIn("rights/gen.json", doc["evidence_sha256"])
        self.t.write("rights/gen.json", '{"edited": true}')
        self.assertFalse(self.verify()["ok"])
        self.assertEqual(self.gate(self.decide(write=False), "music.licence")["status"], "HOLD")

    def test_the_shared_difference_count_must_be_a_whole_number_and_zero(self):
        # RG-03
        for value in (-1, True, False, 0.0, "0", None, [0]):
            self.t.narration["differences_heard_by_both"] = value
            self.t.save()
            self.assertEqual(self.gate(self.decide(write=False), "narration.verification")["status"], "HOLD", repr(value))
        self.t.narration["differences_heard_by_both"] = 2
        self.t.save()
        self.assertEqual(self.gate(self.decide(write=False), "narration.verification")["status"], "FAIL")

    def test_a_region_an_asset_does_not_cover_is_held(self):
        self.t.assets["assets"][0]["regions"] = ["IN", "US"]
        self.t.save()
        doc = self.decide(write=False)
        self.assertEqual(doc["regions"]["IN"], "ELIGIBLE")
        self.assertEqual(doc["regions"]["GB"], "HELD")
        self.assertEqual(doc["verdict"], "HOLD")

    def test_narration_needs_two_recognisers_no_shared_difference_and_a_hearing(self):
        self.t.narration["hearing"] = {"status": "HOLD"}
        self.t.save()
        self.assertEqual(self.gate(self.decide(write=False), "narration.verification")["status"], "HOLD")
        self.t.narration["hearing"] = {"status": "PASS", "kind": "listener", "by": "o", "at": "t"}
        self.t.narration["recognisers"] = ["one"]
        self.t.save()
        self.assertEqual(self.gate(self.decide(write=False), "narration.verification")["status"], "HOLD")
        self.t.narration["recognisers"] = ["one", "two"]
        self.t.narration["differences_heard_by_both"] = 1
        self.t.save()
        self.assertEqual(self.gate(self.decide(write=False), "narration.verification")["status"], "FAIL")
        self.t.narration["differences_heard_by_both"] = 0
        self.t.narration["script"]["sha256"] = "c" * 64
        self.t.save()
        self.assertEqual(self.gate(self.decide(write=False), "narration.verification")["status"], "HOLD")

    def test_disclosure_must_carry_every_credit_and_not_deny_a_synthetic_voice(self):
        self.t.disclosure["description_credits"] = []
        self.t.save()
        self.assertEqual(self.gate(self.decide(write=False), "disclosure.attribution")["status"], "HOLD")
        self.t.disclosure["synthetic_voice"] = False
        self.t.save()
        self.assertEqual(self.gate(self.decide(write=False), "disclosure.attribution")["status"], "FAIL")

    def test_decide_refuses_without_a_film_or_a_policy(self):
        with self.assertRaises(rg.Refused):
            rg.decide(self.t.root, self.t.root / "film" / "absent.mp4")
        (self.t.repo / "contracts/publication-policy.json").unlink()
        with self.assertRaises(rg.Refused):
            rg.decide(self.t.root, self.t.film)


class VerifyTests(Base):
    def test_a_hold_is_not_ok(self):
        self.t.narration["hearing"] = {"status": "HOLD"}
        self.t.save()
        self.decide()
        got = self.verify()
        self.assertEqual((got["ok"], got["verdict"]), (False, "HOLD"))

    def test_another_master_is_refused(self):
        self.decide()
        other = self.t.root / "film" / "other.mp4"
        other.write_bytes(b"other bytes")
        got = rg.verify_decision(rg.decision_path(self.t.root, sha(b"master bytes")), other)
        self.assertFalse(got["ok"])
        self.assertEqual(got["film_sha256"], sha(b"other bytes"))

    def test_evidence_changed_after_the_decision_makes_it_stale(self):
        self.decide()
        self.t.write("rights/review.md", "review, edited")
        self.assertFalse(self.verify()["ok"])

    def test_a_policy_change_makes_it_stale(self):
        self.decide()
        self.t.put_repo("contracts/publication-policy.json", {"version": 2, "whitelist": ACTIVE + ["MY"]})
        self.assertFalse(self.verify()["ok"])

    def test_a_hand_written_pass_with_a_correct_hash_is_refused(self):
        self.t.narration["hearing"] = {"status": "HOLD"}
        self.t.save()
        doc = self.decide()
        for g in doc["gates"]:
            g["status"], g["open"] = "PASS", []
        doc["regions"] = {c: "ELIGIBLE" for c in ACTIVE}
        doc["verdict"] = "PASS"
        doc["decision_sha256"] = rg.decision_sha256(doc)
        path = rg.decision_path(self.t.root, sha(b"master bytes"))
        path.write_text(json.dumps(doc), encoding="utf-8")
        got = self.verify()
        self.assertFalse(got["ok"])
        self.assertIn("the gates are not what the records give now", got["reasons"])

    def test_rehashed_disclosure_credits_and_other_derived_fields_are_refused(self):
        # RG-01: only the decision is rewritten, with a correct hash; the records still say otherwise
        path = rg.decision_path(self.t.root, sha(b"master bytes"))
        for field, value in (("disclosure", {"synthetic_voice": False, "synthetic_or_altered_picture": "none",
                                             "platform_label": None}),
                             ("attribution", []), ("title", "another"),
                             ("film", {"path": "film/other.mp4", "sha256": sha(b"master bytes"), "bytes": 12})):
            doc = self.decide()
            self.assertTrue(self.verify()["ok"])
            doc[field] = value
            doc["decision_sha256"] = rg.decision_sha256(doc)
            path.write_text(json.dumps(doc), encoding="utf-8")
            got = self.verify()
            self.assertFalse(got["ok"], field)
            self.assertTrue(any(field in r for r in got["reasons"]), (field, got["reasons"]))
        doc = self.decide()
        doc["note"] = "extra"
        doc["decision_sha256"] = rg.decision_sha256(doc)
        path.write_text(json.dumps(doc), encoding="utf-8")
        self.assertFalse(self.verify()["ok"])

    def test_an_edited_field_breaks_the_hash(self):
        doc = self.decide()
        doc["title"] = "another"
        path = rg.decision_path(self.t.root, sha(b"master bytes"))
        path.write_text(json.dumps(doc), encoding="utf-8")
        self.assertIn("decision_sha256 does not match the document", self.verify()["reasons"])

    def test_bad_input_never_raises_and_nothing_is_written(self):
        self.decide()
        before = sorted(p.as_posix() for p in self.t.repo.rglob("*"))
        missing = rg.verify_decision(self.t.root / "release" / "absent.json", self.t.film)
        self.assertEqual((missing["ok"], missing["verdict"]), (False, None))
        bad = self.t.root / "release" / "bad.json"
        bad.write_text("{not json", encoding="utf-8")
        self.assertFalse(rg.verify_decision(bad, self.t.film)["ok"])
        bad.write_text(json.dumps({"schema": rg.SCHEMA, "gates": "x", "regions": 3}), encoding="utf-8")
        self.assertFalse(rg.verify_decision(bad, self.t.film)["ok"])
        self.assertFalse(rg.verify_decision(rg.decision_path(self.t.root, sha(b"master bytes")),
                                            self.t.root / "film" / "absent.mp4")["ok"])
        bad.unlink()
        self.assertEqual(before, sorted(p.as_posix() for p in self.t.repo.rglob("*")))


if __name__ == "__main__":
    unittest.main()


# Filesystem, concurrency and revalidation checks; synthetic evidence only.
import os
import pytest
from concurrent.futures import ThreadPoolExecutor

NOW = "2026-12-18T05:00:00Z"

def put(root, name, data):
    p = root / name
    p.parent.mkdir(parents=True, exist_ok=True)
    raw = data if isinstance(data, bytes) else json.dumps(data).encode()
    p.write_bytes(raw)
    return {"path": name, "sha256": hashlib.sha256(raw).hexdigest()}

@pytest.fixture
def title(tmp_path, monkeypatch):
    repo = tmp_path / "repo"
    root = repo / "title"
    root.mkdir(parents=True)
    put(repo, rg.POLICY, {"whitelist": ["IN", "US", "GB", "SG", "PH", "TH"]})
    monkeypatch.setattr(rg, "_TRUSTED_REPO", repo)
    return root, repo

def test_fake_near_policy_cannot_replace_canonical(title):
    root, repo = title
    put(root, rg.POLICY, {"whitelist": ["IN"]})
    assert rg.find_repo_root(root) == repo
    movie = root / "master.mp4"
    movie.write_bytes(b"synthetic master")
    with pytest.raises(rg.Refused, match="cannot replace"):
        rg._compute(root, movie, repo_root=root)

def test_reader_catches_mutation_even_with_restored_mtime(title):
    root, repo = title
    put(root, "e.txt", b"one")
    r = rg._Reader(root, repo)
    assert r.note("e.txt")
    p = root / "e.txt"
    old = p.stat()
    p.write_bytes(b"two")
    os.utime(p, ns=(old.st_atime_ns, old.st_mtime_ns))
    with pytest.raises(rg.Refused): r.stable()
    with pytest.raises(rg.Refused): r.note("e.txt")

def test_reader_rejects_escape_and_changed_symlink(title, tmp_path):
    root, repo = title
    outside = tmp_path / "outside"
    outside.write_bytes(b"private")
    (root / "bad").symlink_to(outside)
    r = rg._Reader(root, repo)
    assert r.path("bad") is None
    assert r.path("../outside") is None
    put(root, "a", b"one"); put(root, "b", b"one")
    (root / "link").symlink_to(root / "a")
    assert r.note("link")
    (root / "link").unlink(); (root / "link").symlink_to(root / "b")
    with pytest.raises(rg.Refused): r.stable()

def test_reader_hash_race_is_refused(title, monkeypatch):
    root, repo = title
    put(root, "e", b"before")
    original = rg._sha_file
    def mutate(p):
        h = original(p)
        Path(p).write_bytes(b"after")
        return h
    monkeypatch.setattr(rg, "_sha_file", mutate)
    with pytest.raises(rg.Refused): rg._Reader(root, repo).note("e")

def synthetic_decision(root, repo):
    refs = [put(root, "rights/licence.txt", b"SYNTHETIC LICENSE FIXTURE"), put(root, "master.mp4", b"FAKE MEDIA")]
    d = {"schema": rg.SCHEMA, "verdict": "HOLD", "evidence_sha256": {x["path"]: x["sha256"] for x in refs},
         "film": {"sha256": refs[1]["sha256"]}, "decided_at": NOW}
    d["decision_sha256"] = rg.decision_sha256(d)
    return d

def test_seal_is_content_addressed_idempotent_and_preserves_documents(title):
    root, repo = title
    d = synthetic_decision(root, repo)
    a = rg.seal_evidence(root, d)
    assert a == rg.seal_evidence(root, d)
    assert rg.verify_evidence_bundle(root, a)
    manifest = json.loads((root / a["path"]).read_bytes())
    assert len(manifest["snapshots"]) == 1
    assert len(manifest["media_store_references"]) == 1
    (root / "rights/licence.txt").unlink()
    assert rg.verify_evidence_bundle(root, a)  # historical snapshot survives input loss; live gate would HOLD

def test_seal_refuses_modified_inputs_and_tampered_documentary_blob(title):
    root, repo = title
    d = synthetic_decision(root, repo)
    a = rg.seal_evidence(root, d)
    blob = root / ".local/release-evidence/blobs" / d["evidence_sha256"]["rights/licence.txt"]
    blob.chmod(0o600); blob.write_bytes(b"tampered")
    assert not rg.verify_evidence_bundle(root, a)
    with pytest.raises(rg.Refused): rg.seal_evidence(root, d)
    (root / "master.mp4").write_bytes(b"changed")
    with pytest.raises(rg.Refused): rg.seal_evidence(root, d)

def event(root, ident="e1", state="open"):
    evidence = put(root, "claim-evidence.txt", b"SYNTHETIC CLAIM EVIDENCE")
    return {"id": ident, "issue_id": "claim1", "kind": "claim", "state": state,
            "review": {"status": "HOLD", "by": "fixture-reviewer", "at": NOW, "evidence": [evidence], "open": ["unresolved"]}}

def test_event_intake_is_idempotent_and_forbids_dispute_actions(title):
    root, _ = title
    e = event(root)
    a = rg.record_compliance_event(root, e, now=NOW)
    assert rg.record_compliance_event(root, e, now=NOW) == a
    e["state"] = "confirmed_violation"
    with pytest.raises(rg.Refused, match="already bound"): rg.record_compliance_event(root, e, now=NOW)
    e["action"] = "dispute"
    with pytest.raises(rg.Refused, match="unsupported"): rg.record_compliance_event(root, e, now=NOW)

def test_claim_resolution_requires_reason_authority_and_evidence(title):
    root, _ = title
    e = event(root, state="resolved")
    with pytest.raises(rg.Refused): rg.record_compliance_event(root, e, now=NOW)
    e["review"].update(status="PASS", open=[])
    with pytest.raises(rg.Refused): rg.record_compliance_event(root, e, now=NOW)
    e["review"].update(lawful_disposition=True, reason="Synthetic claimant withdrawal evidence")
    e["resolution"] = "withdrawn_by_claimant"
    assert rg.record_compliance_event(root, e, now=NOW)["state"] == "resolved"

@pytest.mark.parametrize("damage", ["truncate", "change"])
def test_damaged_event_log_refuses_append(title, damage):
    root, _ = title
    e = event(root)
    rg.record_compliance_event(root, e, now=NOW)
    p = root / "rights/publication-events.jsonl"
    raw = p.read_bytes()
    p.write_bytes(raw[:-1] if damage == "truncate" else raw.replace(b'"kind":"claim"', b'"kind":"takedown"'))
    e["id"] = "e2"
    with pytest.raises(rg.Refused): rg.record_compliance_event(root, e, now=NOW)

def test_event_log_uses_one_exclusive_create_then_one_existing_open(title, monkeypatch):
    root, _ = title
    e = event(root)
    original = os.open
    calls = []
    flags = os.O_RDWR | os.O_NOFOLLOW | os.O_NONBLOCK
    def observed(path, actual_flags, mode=0o777, *, dir_fd=None):
        if path == "publication-events.jsonl":
            calls.append(actual_flags)
            assert dir_fd is not None
            assert actual_flags & os.O_NOFOLLOW and actual_flags & os.O_NONBLOCK
        return original(path, actual_flags, mode, dir_fd=dir_fd)
    monkeypatch.setattr(rg.os, "open", observed)
    first = rg.record_compliance_event(root, e, now=NOW)
    assert rg.record_compliance_event(root, e, now=NOW) == first
    assert calls == [flags | os.O_CREAT | os.O_EXCL, flags | os.O_CREAT | os.O_EXCL, flags]


def test_event_log_disappearance_during_existing_handoff_refuses_without_retry(title, monkeypatch):
    import errno
    root, _ = title
    e = event(root)
    original = os.open
    calls = []
    flags = os.O_RDWR | os.O_NOFOLLOW | os.O_NONBLOCK
    def vanished(path, actual_flags, mode=0o777, *, dir_fd=None):
        if path == "publication-events.jsonl":
            calls.append(actual_flags)
            assert dir_fd is not None
            if actual_flags & os.O_CREAT:
                assert actual_flags & os.O_EXCL
                raise FileExistsError(errno.EEXIST, "synthetic competing creator", path)
            raise FileNotFoundError(errno.ENOENT, "synthetic disappearance before open-existing", path)
        return original(path, actual_flags, mode, dir_fd=dir_fd)
    monkeypatch.setattr(rg.os, "open", vanished)
    with pytest.raises(rg.Refused, match="event log is unavailable") as got:
        rg.record_compliance_event(root, e, now=NOW)
    assert isinstance(got.value.__cause__, FileNotFoundError)
    assert got.value.__cause__.errno == errno.ENOENT
    assert calls == [flags | os.O_CREAT | os.O_EXCL, flags]
    assert not (root / "rights/publication-events.jsonl").exists()


def test_concurrent_events_are_serialized_and_hash_chained(title):
    root, _ = title
    e = event(root)
    def append(i): return rg.record_compliance_event(root, {**e, "id": "event" + str(i)}, now=NOW)
    with ThreadPoolExecutor(max_workers=4) as pool: rows = list(pool.map(append, range(12)))
    assert len({x["event_sha256"] for x in rows}) == 12
    previous = "0" * 64
    for line in (root / "rights/publication-events.jsonl").read_text().splitlines():
        row = json.loads(line)
        assert row["previous_sha256"] == previous
        previous = row["event_sha256"]

def sources(root, url="https://support.google.com/youtube/answer/14328491"):
    ref = put(root, "policy.txt", b"SYNTHETIC POLICY BODY")
    put(root, "rights/publication-contract.json", {"schema": "eav.publication-contract/1", "policies": [{"id": "p1", "url": url, "snapshot": ref}]})
    put(root, "rights/assets.json", {"schema": rg.ASSETS_SCHEMA, "assets": [{"id": "a1", "licence_evidence": {**ref, "url": url}}]})

def test_source_checks_cache_same_url_and_do_not_open_claim_for_unchanged_body(title):
    root, _ = title
    sources(root)
    calls = []
    got = rg.revalidate_sources(root, fetch=lambda u: calls.append(u) or b"SYNTHETIC POLICY BODY", now=NOW)
    assert got["ok"] and len(calls) == 1
    assert not (root / "rights/publication-events.jsonl").exists()

@pytest.mark.parametrize("body", [b"CHANGED POLICY", None])
def test_source_change_or_unavailable_opens_hold_event_without_legal_verdict(title, body):
    root, _ = title
    sources(root)
    got = rg.revalidate_sources(root, fetch=lambda u: body, now=NOW)
    assert not got["ok"]
    rows = [json.loads(s) for s in (root / "rights/publication-events.jsonl").read_text().splitlines()]
    assert rows and all(x["state"] == "open" and x["review"]["status"] == "HOLD" for x in rows)

@pytest.mark.parametrize("url", ["https://localhost/private", "http://support.google.com/x", "https://support.google.com/x?token=hidden"])
def test_source_check_rejects_nonpublic_or_credentialed_sources_before_dispatch(title, url):
    root, _ = title
    sources(root, url)
    def never(u): raise AssertionError("must not dispatch")
    with pytest.raises(rg.Refused): rg.revalidate_sources(root, fetch=never, now=NOW)


@pytest.mark.parametrize("kind", ["leaf_symlink", "parent_symlink", "hardlink"])
def test_event_writer_cannot_write_outside_title(title, tmp_path, kind):
    root, _ = title
    e = event(root)
    outside = tmp_path / "outside"; outside.mkdir()
    target = outside / "unrelated"; target.write_bytes(b"")
    if kind == "parent_symlink":
        (root / "rights").symlink_to(outside)
    else:
        (root / "rights").mkdir()
        link = root / "rights/publication-events.jsonl"
        if kind == "leaf_symlink": link.symlink_to(target)
        else: os.link(target, link)
    with pytest.raises(rg.Refused): rg.record_compliance_event(root, e, now=NOW)
    assert target.read_bytes() == b""


def test_sealing_cannot_follow_private_output_directory_symlink(title, tmp_path):
    root, repo = title
    decision = synthetic_decision(root, repo)
    outside = tmp_path / "unrelated-private"; outside.mkdir()
    (root / ".local").symlink_to(outside)
    with pytest.raises(rg.Refused): rg.seal_evidence(root, decision)
    assert not list(outside.iterdir())


@pytest.mark.parametrize("query", ["%74%6f%6b%65%6e=synthetic-canary", "%2574%256f%256b%2565%256e=synthetic-canary", "api%5fkey=synthetic-canary"])
def test_encoded_credential_queries_are_rejected_before_source_fetch(title, query):
    root, _ = title
    sources(root, "https://support.google.com/youtube/answer/14328491?" + query)
    called = []
    with pytest.raises(rg.Refused): rg.revalidate_sources(root, fetch=lambda u: called.append(u), now=NOW)
    assert called == []


def test_sealed_blob_symlink_escape_is_not_accepted_even_with_identical_bytes(title, tmp_path):
    root, repo = title
    decision = synthetic_decision(root, repo)
    receipt = rg.seal_evidence(root, decision)
    digest = decision["evidence_sha256"]["rights/licence.txt"]
    blob = root / ".local/release-evidence/blobs" / digest
    external = tmp_path / "outside-snapshot"; external.write_bytes(blob.read_bytes())
    blob.unlink(); blob.symlink_to(external)
    assert not rg.verify_evidence_bundle(root, receipt)


# CR3-09: exercise the import-time anchor in real supported directory layouts.
def _load_releasegate_copy(repo, *, mirror=False, canonical=True):
    import importlib.util
    source = Path(rg.__file__).read_bytes()
    suffix = Path("skills/earnalism-audiovisual/software/eav/releasegate.py")
    normal = repo / suffix
    if canonical:
        normal.parent.mkdir(parents=True, exist_ok=True)
        normal.write_bytes(source)
    target = repo / ".agents" / suffix if mirror else normal
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(source)
    spec = importlib.util.spec_from_file_location("eav._policy_anchor_probe", target)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.mark.parametrize("mirror", [False, True])
def test_normal_and_mirror_imports_ignore_planted_policies(tmp_path, mirror):
    repo = tmp_path / "repo"
    module = _load_releasegate_copy(repo, mirror=mirror)
    root = repo / "title"
    put(repo, rg.POLICY, {"whitelist": ACTIVE})
    put(repo / ".agents", rg.POLICY, {"whitelist": ["US"]})
    put(root, rg.POLICY, {"whitelist": ["IN"]})
    put(root, "master.mp4", b"UNREGISTERED SYNTHETIC MASTER")
    assert module.find_repo_root(root) == repo
    doc = module.decide(root, root / "master.mp4", now=NOW, write=False)
    assert set(doc["regions"]) == set(ACTIVE)
    assert doc["evidence_sha256"]["@repo/" + rg.POLICY] == sha((repo / rg.POLICY).read_bytes())
    for planted in (root, repo / ".agents"):
        with pytest.raises(module.Refused, match="cannot replace"):
            module.decide(root, root / "master.mp4", repo_root=planted, now=NOW, write=False)


def test_mirror_does_not_fall_back_to_a_planted_agents_policy(tmp_path):
    repo = tmp_path / "repo"
    module = _load_releasegate_copy(repo, mirror=True)
    root = repo / "title"
    put(repo / ".agents", rg.POLICY, {"whitelist": ["US"]})
    put(root, rg.POLICY, {"whitelist": ["IN"]})
    put(root, "master.mp4", b"UNREGISTERED SYNTHETIC MASTER")
    assert module.find_repo_root(root) is None
    with pytest.raises(module.Refused, match="whitelist of active regions is required"):
        module.decide(root, root / "master.mp4", now=NOW, write=False)


def test_a_standalone_mirror_without_canonical_skill_is_not_trusted(tmp_path):
    repo = tmp_path / "repo"
    module = _load_releasegate_copy(repo, mirror=True, canonical=False)
    put(repo, rg.POLICY, {"whitelist": ACTIVE})
    put(repo / ".agents", rg.POLICY, {"whitelist": ["US"]})
    assert module.find_repo_root(repo) is None


def test_unsupported_module_layout_does_not_search_ancestors_for_policy(tmp_path):
    put(tmp_path, rg.POLICY, {"whitelist": ["US"]})
    assert rg._canonical_repo(tmp_path / "eav/releasegate.py") is None
