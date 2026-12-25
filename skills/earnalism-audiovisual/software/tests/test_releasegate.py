"""The release decision: fail closed, recomputed from the records, bound to the exact master (release-compliance.md).

The contract's own verdict is patched here (eav.prove has its own tests); every other gate reads real files."""
from copy import deepcopy
from datetime import datetime, timezone
import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from eav import prove, releasegate as rg, publication_contract
from eav.publication_contract import USES

ACTIVE = ["IN", "US", "GB", "SG", "PH", "TH"]


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def asset_sha(ident):
    """CR9-05: every fixture row's sha256 is the real hash of a file the title holds (written by Title.asset)."""
    return SCORE_SHA if ident == "score" else sha(b"synthetic bytes of " + ident.encode())


SCORE_SHA = sha(b"synthetic bytes of score")
GENERATION = {"model": "org/music-model", "revision": "r" * 40, "weight_sha256": {"w.safetensors": "e" * 64},
              "seed": 7, "prompt": "a low drone", "steps": 60, "output_sha256": SCORE_SHA}
CLAUSE = "Subject to the terms and conditions of this License, each Contributor " + rg.GRANT_PASSAGES["Apache-2.0"] + " in Source or Object form."
SCORE_LICENCE = "Licence as read.\n" + CLAUSE.replace("a perpetual,", "a perpetual,\n") + "\nEnd."
REVIEW_NAMES = ("commercial_authorization", "third_party_risk", "exclusive_claims")


def clean_music_record(asset="score", asset_sha=SCORE_SHA, title_id="demo", **stem):
    """A record of the registered music schema that says PASS for every item of one stem and holds no negative word."""
    entry = {"id": asset, "asset_sha256": asset_sha, "commercial_authorization": "PASS", "third_party_risk": "PASS",
             "exclusive_claims": {"status": "NO_EXCLUSIVE_CLAIM_RECORDED", "result": "not_claimed"},
             "content_id": {"checked": True, "platform_checks": {"youtube": "PASS", "instagram": "PASS"},
                            "not_applicable": {"youtube": "PASS", "instagram": "PASS"},
                            "master_sha256": sha(b"master bytes"),
                            "upload_identity": {"youtube": "private-upload-youtube", "instagram": "private-upload-instagram"}},
             "monetisation": {"youtube": "eligible_assessed", "instagram": "not_requested"}}
    entry.update(stem)
    doc = {"schema": "eav.ws-f-music-evidence/1", "verdict": "REVIEWED", "per_stem": [entry]}
    if title_id is not None:
        doc["title_id"] = title_id
    return doc


def script_record(script_sha, verdict="HOLD; scoped corpus checks only", nested="HOLD_PENDING_INDEPENDENT_CONTEXT_AND_UNINSPECTED_CORPUS",
                  bound=True, title_id="demo"):
    """A record shaped like the script comparison record (schema eav.script-originality-evidence-handoff/1)."""
    doc = {"schema": "eav.script-originality-evidence-handoff/1",
           "popular_treatments": {"script_sha256": script_sha, "decision": nested},
           "whole_originality_or_legal_clearance": verdict}
    if bound:
        doc["script_sha256"] = script_sha        # CR6-04: the top-level binding the gate now requires
    if title_id is not None:
        doc["title_id"] = title_id               # rules 7: every registered record names the title it is for
    return doc


def region_record(status="HOLD_BODY_NOT_CAPTURED", clearance="NOT_ESTABLISHED", regions=ACTIVE, title_id="demo",
                  script_sha=None):
    """A record shaped like the regional captures record (schema eav.official-regional-copyright-captures/2); the
    top-level title_id and script_sha256 are the binding the gate requires (CR6-05) and the real record does not carry."""
    doc = {"schema": "eav.official-regional-copyright-captures/2",
           "records": [{"region": r, "capture_status": status, "title_clearance": clearance,
                        "worldwide_social_distribution_clearance": clearance} for r in regions]}
    if title_id is not None:
        doc["title_id"] = title_id
    if script_sha is not None:
        doc["script_sha256"] = script_sha
    return doc


def music_record(asset="score", asset_sha=SCORE_SHA, title_id="demo", **stem):
    """A record shaped like the music terms record (schema eav.ws-f-music-evidence/1); its status is HOLD unless changed."""
    entry = {"id": asset, "asset_sha256": asset_sha, "commercial_authorization": "HOLD", "third_party_risk": "HOLD",
             "exclusive_claims": {"status": "NO_EXCLUSIVE_CLAIM_RECORDED", "result": "not_claimed"},
             "content_id": {"checked": False, "result": None, "status": "NOT_SCANNED",
                            "method": "Offline provenance, prompt and terms review only; no Content ID database or similarity scan."},
             "monetisation": {"youtube": "HOLD", "instagram": "HOLD"}}
    entry.update(stem)
    doc = {"schema": "eav.ws-f-music-evidence/1", "verdict": "HOLD_OUTPUT_CLEARANCE_AND_MONETISATION", "per_stem": [entry]}
    if title_id is not None:
        doc["title_id"] = title_id
    return doc


NOTE_REF = {"path": "rights/review.md", "sha256": sha(b"review")}
MASTER_SHA = sha(b"master bytes")


def review_record(item, kind, subject_sha, title_id="demo", verdict="PASS", **over):
    """A record of the generic registered schema eav.release-review/1 (rules 7); every test record is synthetic."""
    doc = {"schema": "eav.release-review/1", "title_id": title_id, "subject": {"kind": kind, "sha256": subject_sha},
           "item": item, "verdict": verdict, "reviewer": "role-reviewer", "producer": "role-producer",
           "reviewed_at": "2026-12-17T11:00:00Z", "basis": "synthetic test basis, not a real review",
           "evidence": [dict(NOTE_REF)], "conditions": [], "quotations": [],
           "scope": {"territories": "worldwide", "uses": sorted(USES)}}
    if item.startswith("content_id_"):
        doc.update(master_sha256=MASTER_SHA)
        if not item.startswith("content_id_not_applicable_"):
            doc.update(upload_identity="private-upload-" + item.rsplit("_", 1)[1])
    doc.update(over)
    return doc


_RECORDS = {}          # registered review records the module-level fixtures cite; every Title writes them


def module_review(item, kind, subject_sha, **over):
    """Make a generic review record at import time (so the module's fixture rows can cite it); a Title writes it."""
    body = json.dumps(review_record(item, kind, subject_sha, **over))
    rel = f"compliance/rv-{item}-{subject_sha[:10]}-{sha(body.encode())[:6]}.json"
    _RECORDS[rel] = body
    return {"path": rel, "sha256": sha(body.encode())}


SCRIPT_BYTES = b"The script.\n"
CLEAN_MUSIC_BODY = json.dumps(clean_music_record())
CLEAN_MUSIC_REF = {"path": "compliance/music-clean.json", "sha256": sha(CLEAN_MUSIC_BODY.encode())}
CLEAN_SCRIPT_BODY = json.dumps(script_record(sha(SCRIPT_BYTES), verdict="PASS", nested="PASS"))
CLEAN_SCRIPT_REF = {"path": "compliance/script-clean.json", "sha256": sha(CLEAN_SCRIPT_BODY.encode())}
CLEAN_REGION_BODY = json.dumps(region_record("CAPTURED", "PASS", script_sha=sha(SCRIPT_BYTES)))
CLEAN_REGION_REF = {"path": "compliance/regions-clean.json", "sha256": sha(CLEAN_REGION_BODY.encode())}


def clause_hash(clause):
    return rg.clause_sha256(clause)


def passing_reviews(asset_sha=SCORE_SHA, licence_sha=None):
    """Three independent PASS reviews of a model-made music row: a registered record that says PASS, plus a note."""
    licence_sha = licence_sha or sha(SCORE_LICENCE.encode())
    held = [dict(CLEAN_MUSIC_REF)] if asset_sha == SCORE_SHA else [dict(NOTE_REF)]      # the legacy record is nested, never alone
    out = {n: {"status": "PASS", "by": "role-reviewer", "at": "2026-12-17T12:00Z",
               "evidence": [module_review(n, "asset", asset_sha, evidence=held), "rights/review.md"], "open": [],
               "asset_sha256": asset_sha, "licence_sha256": licence_sha} for n in REVIEW_NAMES}
    out["commercial_authorization"]["clause_sha256"] = clause_hash(CLAUSE)      # CR6-06
    return out


def content_id_entry(platform, **more):
    return {"checked": True, "method": "platform_checks", "platform": platform, "upload_identity": "private-upload-" + platform,
            "master_sha256": sha(b"master bytes"), "result": "no_match", "at": "2026-12-18T04:00Z",
            "evidence": [module_review("content_id_" + platform, "asset", SCORE_SHA, evidence=[dict(CLEAN_MUSIC_REF)])], **more}


MODEL_MUSIC = {"ai_generated": True, "origin": "ai_generated", "ownership_claim": "owner_authorised_use",
               "generation_record": {"path": "rights/gen.json", "sha256": sha(json.dumps(GENERATION).encode())},
               "licence": "Apache-2.0",
               "licence_evidence": {"path": "rights/pages/score-licence.txt", "sha256": sha(SCORE_LICENCE.encode()),
                                    "spdx_id": "Apache-2.0"},
               "rights_reviews": passing_reviews(),
               "commercial_use_clause": CLAUSE,
               # platform checks on the exact master, one entry per distribution platform (CR5-03, CR6-07)
               "content_id": [content_id_entry("youtube"), content_id_entry("instagram")],
               "monetisation": {"youtube": "not_requested", "instagram": "not_requested"},
               "attribution_reason": "the licence asks for none on audio", "restrictions": "none stated in the licence as read"}


def wording_read_done():
    """A patcher that stands for a valid rights/wording-read.json, for tests of other gate rules."""
    return mock.patch.object(rg, "_wording_read_problem", lambda reader, listing: None)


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
        self.write("rights/pages/score-licence.txt", SCORE_LICENCE)
        self.write(CLEAN_MUSIC_REF["path"], CLEAN_MUSIC_BODY)
        self.write(CLEAN_SCRIPT_REF["path"], CLEAN_SCRIPT_BODY)
        self.write(CLEAN_REGION_REF["path"], CLEAN_REGION_BODY)
        self.write("rights/review.md", "review")
        self.media = {}          # CR9-05: file name -> sha256 of the bytes a .media.json entry names (held in assets/)
        for rel, body in _RECORDS.items():
            self.write(rel, body)
        self.write("rights/gen.json", json.dumps(GENERATION))
        self.write("voice/test-take.wav", "synthetic narration take")
        self.clearance = {"schema": rg.CLEARANCE_SCHEMA,
                          "script": {"path": "script.md", "sha256": sha(b"The script.\n")}}
        for name in rg.CLEARANCE_DECISIONS:
            self.clearance[name] = {"status": "PASS", "by": "role-reviewer", "at": "2026-12-17T12:00Z",
                                    "evidence": [self.review(name, "script", sha(SCRIPT_BYTES)), "rights/review.md"], "open": []}
        # originality and legal release may instead cite the older registered records, which say PASS for the exact script
        self.clearance["originality"]["evidence"] = [self.review("originality", "script", sha(SCRIPT_BYTES), evidence=[dict(CLEAN_SCRIPT_REF)]), "rights/review.md"]
        self.clearance["legal_release"]["evidence"] = [self.review("legal_release", "script", sha(SCRIPT_BYTES), evidence=[dict(CLEAN_REGION_REF)]), "rights/review.md"]
        self.assets = {"schema": rg.ASSETS_SCHEMA, "title": "demo", "producer": "role-producer", "none_used": {"sound": "no effects in this film"},
                       "none_used_review": [self.review("none_used", "master", MASTER_SHA)], "assets": [
            self.asset("day-map", "data", attribution="Earth imagery rendered by Earnalism from NASA Blue Marble data."),
            self.asset("narrator", "voice", ai_generated=True, origin="ai_generated", ownership_claim="licensed_use",
                       rights_reviews=self.three_reviews(asset_sha("narrator"), sha(b"licence page"))),
            self.asset("score", "music", **deepcopy(MODEL_MUSIC))]}
        self.disclosure = {"schema": rg.DISCLOSURE_SCHEMA, "synthetic_voice": True,
                           "synthetic_or_altered_picture": "rendered, not photographed",
                           "platform_label": {"required": True, "page": "rights/pages/nasa.html"},
                           "description_credits": ["Earth imagery rendered by Earnalism from NASA Blue Marble data."],
                           "synthetic_music_or_sound": True, "on_screen_credits": [],
                           "review_evidence": [self.review("disclosure", "master", MASTER_SHA)]}
        self.narration = {"schema": rg.NARRATION_SCHEMA, "script": {"path": "script.md", "sha256": sha(b"The script.\n")},
                          "recognisers": ["whisper-small.en", "parakeet-tdt-0.6b-v2"], "differences_heard_by_both": 0,
                          "takes": [{"id": "p01", "path": "voice/test-take.wav", "sha256": sha(b"synthetic narration take")}],
                          "hearing": {"status": "PASS", "kind": "listener", "by": "role-reviewer", "at": "2026-12-17T12:00Z"}}
        self.narration["hearing"]["evidence"] = [self.review("narration_hearing", "narration", self.narration_sha())]
        self.save()

    def narration_sha(self):
        return rg._narration_sha(sha(SCRIPT_BYTES), self.narration["takes"])

    def review(self, item, kind, subject_sha, **over):
        """Write a generic review record (rules 7) under compliance/ and return its {path, sha256} reference."""
        body = json.dumps(review_record(item, kind, subject_sha, **over))
        rel = f"compliance/rv-{item}-{subject_sha[:10]}-{sha(body.encode())[:6]}.json"
        self.write(rel, body)
        return {"path": rel, "sha256": sha(body.encode())}

    def three_reviews(self, asset_sha, licence_sha):
        return {n: {"status": "PASS", "by": "role-reviewer", "at": "2026-12-17T12:00Z", "open": [],
                    "evidence": [self.review(n, "asset", asset_sha), "rights/review.md"], "asset_sha256": asset_sha,
                    "licence_sha256": licence_sha} for n in REVIEW_NAMES}

    def asset(self, ident, kind, **more):
        row = {"id": ident, "kind": kind, "used_in": ["all"], "source_url": "https://example.org/x", "sha256": asset_sha(ident),
               "licence": "terms read", "licence_evidence": {"path": "rights/pages/nasa.html", "sha256": sha(b"licence page")},
               "commercial_use": "yes", "regions": "all-active", "attribution": None, "ai_generated": False, "notes": ""}
        row.update(more)
        if row["sha256"] == asset_sha(ident):          # CR9-05: the row's bytes are held and a manifest entry names them
            self.write(f"assets/{ident}.bin", "synthetic bytes of " + ident)
            self.media[f"{ident}.bin"] = row["sha256"]
            self.write("assets/.media.json", json.dumps({"files": {n: {"sha256": h, "bytes": 1} for n, h in self.media.items()}}))
        if "rights_review_evidence" not in row:
            row["rights_review_evidence"] = [self.review("asset_rights", "asset", row["sha256"])]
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
        # Rules 14: the person's read of the wording is taken as done here, as the contract layer is below; WordingReadTests
        # exercises the real step.
        self.read_checks = wording_read_done(); self.read_checks.start(); self.addCleanup(self.read_checks.stop)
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


class WordingReadTests(Base):
    """Rules 14: a PASS only where someone other than the producer has read the exact wording it rests on."""

    def setUp(self):
        super().setUp()
        self.read_checks.stop()

    def record(self, digest, **over):
        doc = {"schema": rg.WORDING_READ_SCHEMA, "title_id": "demo", "list_sha256": digest, "opened": [], "reader": "role-reader",
               "reader_role": "independent-reviewer", "producer": "role-producer", "read_at": "2026-12-17T11:30:00Z",
               "verdict": "no unresolved condition found"}
        doc.update(over)
        self.t.write(rg.WORDING_READ, json.dumps(doc))

    def digest(self):
        return self.decide(write=False)["wording_read_list"]["sha256"]

    def assert_not_read(self, doc):
        self.assertEqual(doc["verdict"], "HOLD")
        self.assertEqual([g["id"] for g in doc["gates"] if g["status"] != "HOLD"], [])
        self.assertTrue(any(o.startswith(rg.NOT_READ) for g in doc["gates"] for o in g["open"]))

    def test_without_a_record_every_gate_holds_and_with_one_the_title_passes(self):
        doc = self.decide(write=False)
        self.assert_not_read(doc)
        self.assertTrue(all(any(o.startswith(rg.NOT_READ) for o in g["open"]) for g in doc["gates"]))
        listed = doc["wording_read_list"]
        self.assertEqual(listed["count"], len(listed["entries"]))
        texts = {e["text"] for e in listed["entries"]}
        for text in ("synthetic test basis, not a real review", "none stated in the licence as read", "PASS",
                     "rendered, not photographed"):
            self.assertIn(text, texts)
        self.record(listed["sha256"])
        doc = self.decide()
        self.assertEqual(doc["verdict"], "PASS", [g["open"] for g in doc["gates"] if g["status"] != "PASS"])
        self.assertEqual(doc["wording_read_list"], listed)                     # the record is not part of what it reads
        self.assertIn(rg.WORDING_READ, doc["evidence_sha256"])
        self.assertTrue(self.verify()["ok"], self.verify()["reasons"])

    def test_a_record_that_is_not_an_independent_read_of_this_list_holds(self):
        digest = self.digest()
        self.record(digest)
        self.assertEqual(self.decide(write=False)["verdict"], "PASS")
        for name, over in (("another list", {"list_sha256": "0" * 64}), ("the producer", {"reader": "role-producer"}),
                           ("the producer in capitals", {"reader": "Role-Producer"}), ("a name", {"reader": "A Person"}),
                           ("no role", {"reader_role": ""}), ("another producer", {"producer": "role-other"}),
                           ("another title", {"title_id": "other"}), ("no zone", {"read_at": "2026-12-17T11:30"}),
                           ("read tomorrow", {"read_at": "2026-12-19T00:00:00Z"}), ("another verdict", {"verdict": "PASS"}),
                           ("padded verdict", {"verdict": "no unresolved condition found "}), ("an extra key", {"note": "x"})):
            with self.subTest(name):
                self.record(digest, **over)
                self.assert_not_read(self.decide(write=False))

    def test_any_change_to_a_listed_string_voids_the_record(self):
        def change(name):
            if name == "row note":
                self.t.assets["assets"][0]["notes"] = "read again"
            elif name == "restrictions":
                self.t.assets["assets"][2]["restrictions"] += "."
            elif name == "disclosure":
                self.t.disclosure["synthetic_or_altered_picture"] += " "
            else:
                self.t.write("rights/review.md", "review, edited")
            self.t.save()
        for name in ("row note", "restrictions", "disclosure", "a cited prose file"):
            with self.subTest(name):
                before = self.digest()
                self.record(before)
                self.assertEqual(self.decide(write=False)["verdict"], "PASS")
                change(name)
                self.assertNotEqual(self.digest(), before)
                self.assert_not_read(self.decide(write=False))

    def test_the_step_only_adds_holds(self):
        self.t.clearance["ownership"]["status"] = "HOLD"
        self.t.clearance["factual_verification"]["status"] = "FAIL"
        self.t.save()
        unread = self.decide(write=False)
        self.record(unread["wording_read_list"]["sha256"])
        read = self.decide(write=False)
        rank = {"PASS": 0, "HOLD": 1, "FAIL": 2}
        for a, b in zip(unread["gates"], read["gates"]):
            self.assertGreaterEqual(rank[a["status"]], rank[b["status"]], a["id"])
            self.assertEqual([o for o in a["open"] if not o.startswith(rg.NOT_READ)], b["open"], a["id"])
        self.assertEqual(read["verdict"], "FAIL")
        self.assertEqual(unread["verdict"], "FAIL")

    # ---- RC14-01: the list is what a PASS relies on ----------------------------------------------------------------------
    def listed(self):
        return self.decide(write=False)["wording_read_list"]

    def read_and_pass(self, **over):
        listed = self.listed()
        self.record(listed["sha256"], opened=listed["opened_required"], **over)
        doc = self.decide()
        self.assertEqual(doc["verdict"], "PASS", [g["open"] for g in doc["gates"] if g["status"] != "PASS"])
        return doc

    def test_logs_the_decision_and_the_read_itself_do_not_void_a_read(self):
        log = self.t.root / "decisions.jsonl"
        log.write_text('{"note": "first job"}\n')
        self.t.write("docs/heartbeat.json", "{}")
        listed = self.read_and_pass()["wording_read_list"]
        with open(log, "a") as handle:
            handle.write('{"note": "release decided and wording read; not cleared, awaiting counsel"}\n')
        self.t.write("docs/heartbeat.json", '{"beat": 2}')
        self.assertEqual(self.listed(), listed)
        self.assertEqual(self.decide()["verdict"], "PASS")
        self.assertEqual(self.listed(), listed)                                # nor does writing the decision, twice
        self.assertFalse([f for f in listed["files"] if "decisions" in f or "heartbeat" in f or f == rg.WORDING_READ])

    def test_a_live_log_cited_whole_holds_and_an_excerpt_file_is_listed_with_its_text(self):
        line = '{"note": "editorial approval of the wording"}\n'
        self.t.write("decisions.jsonl", line)
        evidence = self.t.clearance["editorial_approval"]["evidence"]
        evidence.append("decisions.jsonl")
        self.t.save()
        doc = self.decide(write=False)
        regions = [g for g in doc["gates"] if g["id"] == "regions.eligibility"][0]
        self.assertEqual(regions["status"], "HOLD")
        self.assertTrue(any("decisions.jsonl is a live log" in o for o in regions["open"]), regions["open"])
        self.assertNotIn("decisions.jsonl", doc["wording_read_list"]["files"])
        self.excerpt("rights/excerpts/approval.json", "decisions.jsonl", 1, 1, line)
        evidence[-1] = "rights/excerpts/approval.json"
        self.t.save()
        listed = self.read_and_pass()["wording_read_list"]
        texts = [e["text"] for e in listed["entries"]]
        self.assertIn(line, texts)                                             # the text, not only its hash
        self.assertIn("excerpt of decisions.jsonl, lines 1 to 1", texts)
        with open(self.t.root / "decisions.jsonl", "a") as handle:
            handle.write('{"note": "a later entry"}\n')                       # the log grows: the lines are still there
        self.assertEqual(self.listed(), listed)
        self.t.write("decisions.jsonl", line.replace("approval", "refusal of approval"))
        self.assert_excerpt_refused("rights/excerpts/approval.json")

    # ---- RC14-10: an excerpt is bound to its source -----------------------------------------------------------------------
    def excerpt(self, rel, src, first, last, text, **over):
        doc = {"schema": rg.EXCERPT_SCHEMA, "source": src, "source_sha256": sha((self.t.root / src).read_bytes()),
               "first_line": first, "last_line": last, "text": text}
        doc.update(over)
        self.t.write(rel, json.dumps(doc))

    def assert_excerpt_refused(self, rel):
        doc = self.decide(write=False)
        regions = self.gate(doc, "regions.eligibility")
        self.assertEqual(regions["status"], "HOLD")
        self.assertTrue(any(rel + " is not a bound excerpt" in o for o in regions["open"]), regions["open"])
        self.assertNotEqual(doc["verdict"], "PASS")

    def test_an_excerpt_not_bound_to_its_source_is_not_relied_on(self):
        first, rest = "The estate clears the text for commercial use.\n", "The fee was paid in full.\n"
        self.t.write("rights/letter.txt", first + rest)
        rel = "rights/excerpts/letter.json"
        self.t.clearance["editorial_approval"]["evidence"].append(rel)
        self.t.save()
        self.excerpt(rel, "rights/letter.txt", 1, 1, first)
        listed = self.read_and_pass()["wording_read_list"]
        self.assertIn("excerpt of rights/letter.txt, lines 1 to 1 of 2", [e["text"] for e in listed["entries"]])
        for name, args, over in (
                ("other text", (1, 1, first.replace("clears", "cleared")), {}), ("part of a line", (1, 1, "The estate"), {}),
                ("other lines", (2, 2, first), {}), ("past the end", (1, 3, first + rest), {}), ("line zero", (0, 1, first), {}),
                ("another sha", (1, 1, first), {"source_sha256": "0" * 64}),
                ("prefix sha of a file that is no log", (1, 1, first), {"source_sha256": sha(first.encode())}),
                ("no source", (1, 1, first), {"source": "rights/none.txt"}), ("itself", (1, 1, first), {"source": rel}),
                ("outside", (1, 1, first), {"source": "../../../x"}), ("an extra key", (1, 1, first), {"note": "x"}),
                ("a number as text", (1, 1, first), {"first_line": "1"})):
            with self.subTest(name):
                self.excerpt(rel, "rights/letter.txt", *args, **over)
                self.assert_excerpt_refused(rel)
        self.excerpt(rel, "rights/letter.txt", 1, 1, first)
        self.t.write("rights/letter.txt", first + "This is subject to payment of the fee.\n")     # the source changes
        self.assert_excerpt_refused(rel)
        bare = "rights/excerpts/letter.txt"                                    # a bare copy in the excerpts folder
        self.t.write(bare, first)
        self.t.clearance["editorial_approval"]["evidence"][-1] = bare
        self.t.save()
        self.assert_excerpt_refused(bare)

    # ---- RC14-11, RC14-12 --------------------------------------------------------------------------------------------------
    def test_no_spelling_of_the_producer_reads_and_no_read_predates_what_it_read(self):
        digest = self.digest()
        for reader in ("producer", "the-producer", "x-role-producer", "producer-role", "role-pr0ducer", "r0le_producer",
                       "producer.role", "root", "role-root", "role"):
            with self.subTest(reader):
                self.record(digest, reader=reader)
                self.assert_not_read(self.decide(write=False))
        self.assertEqual(self.listed()["newest_record_at"], "2026-12-17T11:00:00+00:00")
        self.record(digest, read_at="2026-12-17T10:59:59Z")
        doc = self.decide(write=False)
        self.assert_not_read(doc)
        self.assertTrue(any("read_at predates" in o for g in doc["gates"] for o in g["open"]))

    def test_keys_over_empty_containers_and_a_pdf_that_decodes_are_shown(self):
        self.cite(b'{"declined": [], "refused_by": {}}', "rights/note.json")
        self.assertLessEqual({"declined", "refused_by"}, {e["text"] for e in self.listed()["entries"]})
        raw = b"%PDF-1.4\nstream of plain bytes\n"
        self.cite(raw, "rights/terms-note")
        listed = self.listed()
        self.assertEqual(listed["opened_required"], [sha(raw)])
        self.assertLessEqual({raw.decode(), "not text: open it; sha256 " + sha(raw)}, {e["text"] for e in listed["entries"]})

    def test_only_the_contract_in_force_is_listed(self):
        for n in (1, 2):
            self.t.write(f"prove/contract-v{n}.json", json.dumps({"note": f"contract wording {n}"}))
        patch = mock.patch.object(prove, "governing", return_value={"version": 2})
        patch.start()
        self.addCleanup(patch.stop)
        listed = self.read_and_pass()["wording_read_list"]
        self.assertIn("prove/contract-v2.json", listed["files"])
        self.assertNotIn("prove/contract-v1.json", listed["files"])
        self.t.write("prove/contract-v1.json", json.dumps({"note": "an older text, edited"}))
        self.assertEqual(self.listed(), listed)
        self.t.write("prove/contract-v2.json", json.dumps({"note": "the contract in force, edited"}))
        self.assertNotEqual(self.listed()["sha256"], listed["sha256"])
        self.assert_not_read(self.decide(write=False))

    def test_a_superseded_record_cited_whole_holds(self):
        for n in (1, 2):
            self.t.write(f"prove/contract-v{n}.json", json.dumps({"note": f"contract wording {n}"}))
        patch = mock.patch.object(prove, "governing", return_value={"version": 2})
        patch.start()
        self.addCleanup(patch.stop)
        evidence = self.t.clearance["editorial_approval"]["evidence"]
        for rel in ("rights/script-clearance-v1.md", "rights/record-superseded.json", "prove/contract-v1.json"):
            with self.subTest(rel):
                if not rel.startswith("prove/"):
                    self.t.write(rel, json.dumps({"note": "an older record"}))
                evidence.append(rel)
                self.t.save()
                doc = self.decide(write=False)
                gate = [g for g in doc["gates"] if g["id"] == "regions.eligibility"][0]
                self.assertEqual(gate["status"], "HOLD")
                self.assertTrue(any(rel + " is a superseded record" in o for o in gate["open"]), gate["open"])
                self.assertNotIn(rel, doc["wording_read_list"]["files"])
                evidence.pop()

    def test_any_change_to_any_relied_on_file_is_noticed(self):
        listed = self.read_and_pass()["wording_read_list"]
        for entry in listed["entries"]:
            self.assertTrue({place.split("#")[0] for place in entry["at"]} <= set(listed["files"]), entry)
        self.assertEqual(len({e["text"] for e in listed["entries"]}), listed["count"])       # each distinct string once
        self.assertEqual(sorted(listed["gates"]), sorted(rg.GATES))
        self.assertIn("rights/script-clearance.json", listed["files"])                        # the clearance in force
        changed = 0
        for rel in sorted(listed["files"]):
            path = self.t.repo / rel[len(rg.REPO):] if rel.startswith(rg.REPO) else self.t.root / rel
            raw = path.read_bytes()
            path.write_bytes(raw + b" ")
            try:
                self.assertNotEqual(self.decide(write=False)["verdict"], "PASS", rel)
                changed += 1
            finally:
                path.write_bytes(raw)
        self.assertEqual(changed, len(listed["files"]))
        self.assertEqual(self.decide(write=False)["verdict"], "PASS")

    def test_a_gate_that_is_not_at_pass_lists_nothing(self):
        self.t.clearance["ownership"]["status"] = "HOLD"
        self.t.save()
        listed = self.listed()
        self.assertNotIn("script.ownership", listed["gates"])
        self.verdict = "ACCEPTANCE PENDING"
        for rel in ("rights/assets.json", "rights/script-clearance.json", "voice/narration-verification.json",
                    "rights/disclosure.json"):
            (self.t.root / rel).unlink()
        doc = self.decide(write=False)
        self.assertEqual([g["id"] for g in doc["gates"] if g["status"] == "PASS"], [])
        self.assertEqual(doc["wording_read_list"]["count"], 0)
        self.assertFalse(any(o.startswith(rg.NOT_READ) for g in doc["gates"] for o in g["open"]))

    # ---- RC14-02: nothing cited passes unread ----------------------------------------------------------------------------
    def cite(self, raw, name="rights/counsel-note"):
        (self.t.root / name).write_bytes(raw)
        evidence = self.t.clearance["editorial_approval"]["evidence"]
        if name not in evidence:
            evidence.append(name)
        self.t.save()

    def test_text_in_another_encoding_holds_and_names_the_file(self):
        words = "Cleared, subject to counsel."
        for label, raw in (("utf-16", words.encode("utf-16")), ("utf-16 without a mark", words.encode("utf-16-le")),
                           ("latin-1", "Refus\u00e9 by the licensor.".encode("latin-1")),
                           ("a wrong byte-order mark", b"\xff\xfe" + words.encode()), ("unknown bytes", b"\x81\x00\x9d")):
            with self.subTest(label):
                self.cite(raw)
                doc = self.decide(write=False)
                regions = [g for g in doc["gates"] if g["id"] == "regions.eligibility"][0]
                self.assertEqual(regions["status"], "HOLD")
                self.assertTrue(any("rights/counsel-note" in o and "wording cannot be read" in o for o in regions["open"]),
                                regions["open"])

    def test_cited_binary_evidence_has_to_be_opened_by_name(self):
        for label, raw in (("pdf", b"%PDF-1.7\n\x81\x00 licence"), ("png", b"\x89PNG\r\n\x1a\n\x00\x00 shot")):
            with self.subTest(label):
                self.cite(raw)
                listed = self.listed()
                self.assertEqual(listed["opened_required"], [sha(raw)])
                self.assertIn("not text: open it; sha256 " + sha(raw), [e["text"] for e in listed["entries"]])
                for opened in ([], [sha(b"other")], [sha(raw), sha(b"other")]):
                    self.record(listed["sha256"], opened=opened)
                    self.assert_not_read(self.decide(write=False))
                self.read_and_pass()
                (self.t.root / "rights/counsel-note").write_bytes(raw + b"!")
                self.assert_not_read(self.decide(write=False))

    # ---- RC14-06: who read it, and no hidden values ----------------------------------------------------------------------
    def test_the_reader_is_not_the_producer_under_another_spelling(self):
        digest = self.digest()
        for name, over in (("separator", {"reader": "role_producer"}), ("dot", {"reader": "role-producer."}),
                           ("glued", {"reader": "RoleProducer"}), ("numbered", {"reader": "role-producer-2"}),
                           ("producer role", {"reader_role": "producer"}), ("free role", {"reader_role": "editor"}),
                           ("opened missing", {"opened": None})):
            with self.subTest(name):
                self.record(digest, **over)
                self.assert_not_read(self.decide(write=False))

    def test_a_repeated_key_never_hides_a_value(self):
        digest = self.digest()
        self.record(digest)
        body = (self.t.root / rg.WORDING_READ).read_text()
        for first in ('"verdict": "conditions found"', '"reader": "role-producer"'):
            with self.subTest(first):
                (self.t.root / rg.WORDING_READ).write_text("{" + first + ", " + body[1:])
                self.assert_not_read(self.decide(write=False))
        self.cite(b'{"approved": "no", "approved": "yes"}', "rights/note.json")
        doc = self.decide(write=False)
        regions = [g for g in doc["gates"] if g["id"] == "regions.eligibility"][0]
        self.assertEqual(regions["status"], "HOLD")
        self.assertTrue(any("rights/note.json" in o and "duplicate key" in o for o in regions["open"]), regions["open"])

    def test_a_repeated_key_in_a_ledger_the_gate_relies_on_holds(self):
        self.t.write("prove/tests.jsonl", '{"result": "FAIL", "result": "PASS"}\n')
        doc = self.decide(write=False)
        gate = [g for g in doc["gates"] if g["id"] == "prove.verdict"][0]
        self.assertEqual(gate["status"], "HOLD")
        self.assertTrue(any("prove/tests.jsonl is not strict JSON" in o for o in gate["open"]), gate["open"])

    def test_bare_values_reach_the_reader_with_their_keys(self):
        self.cite(b'{"clear": false, "seats": 0, "territory": null, "the licensor agreed": {"by": "role-x"}}',
                  "rights/note.json")
        texts = {e["text"] for e in self.listed()["entries"]}
        self.assertLessEqual({"clear: false", "seats: 0", "territory: null", "the licensor agreed"}, texts)

    def test_an_open_list_on_a_row_holds_even_when_the_wording_was_read(self):
        for name, more in (("open", {"open": ["plan in force not recorded"]}),
                           ("generation.open", {"generation": {"open": ["entitlement not recorded"]}}),
                           ("not a list", {"open": "one thing"})):
            with self.subTest(name):
                row = self.t.assets["assets"][0]
                row.pop("open", None), row.pop("generation", None)
                row.update(more)
                self.t.save()
                self.record(self.digest())
                gate = self.gate(self.decide(write=False), "assets.rights")
                self.assertEqual(gate["status"], "HOLD")
                self.assertIn("list is not empty", " ".join(gate["open"]))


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
        # CR5-04: the three rights reviews bind the asset bytes, so a row without any sha256 can no longer reach PASS
        # (the old test passed a review that bound nothing); restore the bytes the reviews name
        self.t.save()
        self.assertEqual(self.gate(self.decide(write=False), "music.licence")["status"], "HOLD")
        row["sha256"] = SCORE_SHA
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


class EvidenceContentTests(Base):
    """CR5-01 to CR5-03: the gate reads what the cited evidence says, and the typed Content ID and monetisation values."""

    def put(self, rel, doc):
        body = json.dumps(doc)
        self.t.write(rel, body)
        return {"path": rel, "sha256": sha(body.encode())}

    def score(self, **more):
        row = self.t.assets["assets"][2]
        row.update(more)
        self.t.save()
        return row

    def music(self):
        return self.gate(self.decide(write=False), "music.licence")

    def wrapped(self, item, kind, sha_value, legacy, **over):
        """CR8-02: a legacy record supports a PASS only nested inside a release-review record for the same item."""
        return self.t.review(item, kind, sha_value, evidence=[legacy, dict(NOTE_REF)], **over)

    def originality(self, evidence):
        c = self.t.clearance["originality"]
        c["evidence"] = evidence
        self.t.save()
        reader = rg._Reader(self.t.root, self.t.repo)
        reader.title_id, reader.producer, reader.now = "demo", "role-producer", datetime(2026, 12, 17, 12, tzinfo=timezone.utc)
        return rg._decision(reader, c, "originality", "rights/script-clearance.json",
                            {"decision": "originality", "script_sha256": sha(b"The script.\n"), "regions": ACTIVE,
                             })

    def test_probe_g_originality_pass_citing_a_record_that_says_hold_is_refused(self):
        ref = self.put("compliance/script.json", script_record(sha(b"The script.\n")))
        status, opens = self.originality([ref])
        self.assertEqual(status, "HOLD")
        self.assertTrue(any("PASS refused" in o and "whole_originality_or_legal_clearance" in o for o in opens), opens)
        self.assertEqual(self.gate(self.decide(write=False), "script.originality")["status"], "HOLD")

    def test_originality_pass_citing_a_record_that_says_pass_for_the_exact_script_still_passes(self):
        h = sha(b"The script.\n")
        ref = self.put("compliance/script.json", script_record(h, verdict="PASS", nested="PASS"))
        self.assertEqual(self.originality([ref])[0], "HOLD")              # CR8-02: a legacy record alone names no reviewer
        self.assertEqual(self.originality([self.wrapped("originality", "script", h, ref)]), ("PASS", []))
        wrong = self.put("compliance/script.json", script_record("f" * 64, verdict="PASS", nested="PASS"))
        self.assertEqual(self.originality([self.wrapped("originality", "script", h, wrong)])[0], "HOLD")   # bound to another script
        nested = script_record(h, verdict="PASS", nested="PASS")
        nested["popular_treatments"]["decision"] = "HOLD_PENDING_CONTEXT"
        self.assertEqual(self.originality([self.wrapped("originality", "script", h, self.put("compliance/script.json", nested))])[0], "HOLD")

    # ---------------------------------------------------------------- CR6 (rules 6)
    def test_cr6_04_a_script_record_must_carry_the_cleared_scripts_hash_at_its_top_level(self):
        h = sha(b"The script.\n")
        for label, doc in (("no top-level hash", script_record(h, "PASS", "PASS", bound=False)),
                           ("another hash", dict(script_record(h, "PASS", "PASS"), script_sha256="f" * 64))):
            status, opens = self.originality([self.wrapped("originality", "script", h, self.put("compliance/script.json", doc))])
            self.assertEqual(status, "HOLD", label)
            self.assertTrue(any("script_sha256" in o for o in opens), (label, opens))
        good = self.put("compliance/script.json", script_record(h, "PASS", "PASS"))
        self.assertEqual(self.originality([self.wrapped("originality", "script", h, good)]), ("PASS", []))

    def test_cr6_09_the_decision_document_lists_unchecked_evidence_also_on_pass(self):
        doc = self.decide(write=False)
        self.assertIn("unchecked_evidence", doc)
        self.assertIsInstance(doc["unchecked_evidence"], list)
        note = {"path": "rights/review.md", "sha256": sha(b"review")}
        c = self.t.clearance["originality"]
        c["evidence"] = [self.wrapped("originality", "script", sha(SCRIPT_BYTES), dict(CLEAN_SCRIPT_REF)), note]
        self.t.save()
        doc = self.decide(write=False)
        self.assertIn("rights/review.md", doc["unchecked_evidence"])
        self.assertEqual(self.gate(doc, "script.originality")["status"], "PASS")
        self.assertEqual(self.gate(doc, "script.originality")["open"], [])      # listed, but not an open item

    def test_cr6_02_a_duplicate_key_in_cited_evidence_is_refused(self):
        body = json.dumps(script_record(sha(b"The script.\n"), "PASS", "PASS"))[:-1] + ', "whole_originality_or_legal_clearance": "HOLD"}'
        self.t.write("compliance/dup.json", body)
        status, opens = self.originality([{"path": "compliance/dup.json", "sha256": sha(body.encode())}])
        self.assertEqual(status, "HOLD")
        self.assertTrue(any("duplicate key" in o for o in opens), opens)

    def test_a_record_with_no_status_for_the_decision_or_that_cannot_be_parsed_refuses_pass(self):
        ref = self.put("compliance/music.json", music_record())
        status, opens = self.originality([ref])                       # a music record says nothing about originality
        self.assertEqual(status, "HOLD")
        self.assertTrue(any("has no status for originality" in o for o in opens), opens)
        self.t.write("compliance/broken.json", "{not json")
        status, opens = self.originality(["compliance/broken.json"])
        self.assertEqual(status, "HOLD")
        self.assertTrue(any("cannot be parsed" in o for o in opens), opens)

    def test_unknown_schema_evidence_is_context_that_counts_for_nothing_and_is_named(self):
        self.t.write("rights/note.json", json.dumps({"schema": "some.other/1", "status": "noted"}))
        decision = self.t.clearance["originality"]
        decision["evidence"] = ["rights/review.md", "rights/note.json"]
        reader = rg._Reader(self.t.root, self.t.repo)
        reader.title_id, reader.producer, reader.now = "demo", "role-producer", datetime(2026, 12, 17, 12, tzinfo=timezone.utc)
        status, opens = rg._decision(reader, decision, "originality", "x", {"decision": "originality", "script_sha256": sha(SCRIPT_BYTES)})
        self.assertEqual(status, "HOLD")                                        # rules 7: no registered record says PASS
        self.assertTrue(any("no registered, hash-bound review record" in o for o in opens), opens)
        self.assertEqual(sorted(reader.unchecked), ["rights/note.json", "rights/review.md"])
        decision["evidence"] = [self.t.review("originality", "script", sha(SCRIPT_BYTES)), "rights/review.md", "rights/note.json"]
        reader = rg._Reader(self.t.root, self.t.repo)
        reader.title_id, reader.producer, reader.now = "demo", "role-producer", datetime(2026, 12, 17, 12, tzinfo=timezone.utc)
        self.assertEqual(rg._decision(reader, decision, "originality", "x", {"decision": "originality", "script_sha256": sha(SCRIPT_BYTES)}),
                         ("PASS", []))                                          # beside a registered PASS they are only context
        self.assertEqual(sorted(reader.unchecked), ["rights/note.json", "rights/review.md"])
        decision["open"] = ["one passage close to its source"]
        status, opens = rg._decision(reader, decision, "originality", "x", {"decision": "originality", "script_sha256": sha(SCRIPT_BYTES)})
        self.assertEqual(status, "HOLD")
        self.assertTrue(any("evidence content not machine-checked" in o for o in opens), opens)

    def test_probe_c_the_word_hold_is_not_a_monetisation_value(self):
        for bad in ({"youtube": "HOLD", "instagram": "HOLD"}, {"youtube": "unknown", "instagram": "not_requested"},
                    {"youtube": "no claim recorded", "instagram": "no claim recorded"}, {"youtube": "not_requested"},
                    {"youtube": "ELIGIBLE_ASSESSED", "instagram": "not_requested"}, None):
            self.score(monetisation=bad)
            gate = self.music()
            self.assertEqual(gate["status"], "HOLD", bad)
            self.assertTrue(any("monetisation" in o for o in gate["open"]), bad)
        self.score(monetisation={"youtube": "not_eligible", "instagram": "not_requested"})
        self.assertEqual(self.music()["status"], "PASS")

    def test_eligible_assessed_needs_hash_bound_evidence_that_does_not_itself_hold(self):
        self.score(monetisation={"youtube": "eligible_assessed", "instagram": "not_requested"})
        self.assertEqual(self.music()["status"], "HOLD")                                     # no evidence at all
        self.score(monetisation={"youtube": "eligible_assessed", "instagram": "not_requested",
                                 "evidence": [{"path": "rights/review.md", "sha256": "0" * 64}]})
        self.assertEqual(self.music()["status"], "HOLD")                                     # hash does not match
        ref = self.put("compliance/music.json", music_record())                              # says HOLD for the stem
        self.score(monetisation={"youtube": "eligible_assessed", "instagram": "not_requested", "evidence": [ref]})
        gate = self.music()
        self.assertEqual(gate["status"], "HOLD")
        self.assertTrue(any("monetisation" in o and "does not assess" in o for o in gate["open"]), gate["open"])
        ref = self.put("compliance/music.json", clean_music_record(monetisation={"youtube": "eligible_assessed", "instagram": "not_requested"}))
        yt = self.wrapped("monetisation_youtube", "asset", SCORE_SHA, ref)
        ig = self.wrapped("monetisation_instagram", "asset", SCORE_SHA, ref)
        self.score(monetisation={"youtube": "eligible_assessed", "instagram": "not_requested", "evidence": [yt]})
        self.assertEqual(self.music()["status"], "PASS")                                      # only youtube is claimed
        self.score(monetisation={"youtube": "eligible_assessed", "instagram": "eligible_assessed", "evidence": {"youtube": [yt], "instagram": [ig]}})
        self.assertEqual(self.music()["status"], "HOLD")                                      # the record says not_requested for instagram
        ref = self.put("compliance/music.json", clean_music_record(monetisation={"youtube": "eligible_assessed", "instagram": "eligible_assessed"}))
        yt, ig = (self.wrapped("monetisation_" + p, "asset", SCORE_SHA, ref) for p in ("youtube", "instagram"))
        self.score(monetisation={"youtube": "eligible_assessed", "instagram": "eligible_assessed", "evidence": {"youtube": [yt], "instagram": [ig]}})
        self.assertEqual(self.music()["status"], "PASS")

    def test_probe_d2_checked_true_with_any_method_text_is_not_a_content_id_result(self):
        for method in ("Offline provenance, prompt and terms review only; no Content ID database or similarity scan.",
                       "fingerprint search", "", "Platform_Checks"):
            self.score(content_id={"checked": True, "method": method, "result": "no_match", "at": "2026-12-18T19:08Z"})
            gate = self.music()
            self.assertEqual(gate["status"], "HOLD", method)
            self.assertTrue(any("Content ID" in o for o in gate["open"]), method)

    def test_platform_checks_need_the_exact_master_an_upload_identity_and_evidence(self):
        good = deepcopy(MODEL_MUSIC["content_id"])
        self.score(content_id=good)
        self.assertEqual(self.music()["status"], "PASS")
        for patch, why in (({"master_sha256": "a" * 64}, "exact master"), ({"master_sha256": None}, "exact master"),
                           ({"upload_identity": " "}, "upload identity"), ({"platform": "vimeo"}, "upload identity"),
                           ({"evidence": []}, "no evidence"), ({"evidence": [{"path": "rights/review.md", "sha256": "0" * 64}]}, "hash"),
                           ({"evidence": None}, "no evidence")):
            self.score(content_id=[{**good[0], **patch}, good[1]])
            gate = self.music()
            self.assertEqual(gate["status"], "HOLD", patch)
        # evidence that is a record of a known schema saying NOT_SCANNED cannot support a completed platform check
        ref = self.put("compliance/music.json", music_record())
        self.score(content_id=[{**good[0], "evidence": [ref]}, good[1]])
        gate = self.music()
        self.assertEqual(gate["status"], "HOLD")
        self.assertTrue(any("records no PASS in content_id.platform_checks" in o for o in gate["open"]), gate["open"])

    def test_a_limited_corpus_scan_is_a_risk_note_and_never_satisfies_the_gate(self):
        scan = {"checked": True, "method": "limited_corpus_scan", "tool": "a fingerprint tool", "version": "1.2",
                "corpus": "a small local reference set", "evidence": [{"path": "rights/review.md", "sha256": sha(b"review")}],
                "result": "no_match", "at": "2026-12-18T19:08Z"}
        self.score(content_id=scan)
        gate = self.music()
        self.assertEqual(gate["status"], "HOLD")
        self.assertTrue(any("risk note" in o for o in gate["open"]), gate["open"])
        self.score(content_id={**scan, "tool": None})
        self.assertTrue(any("tool, version and corpus" in o for o in self.music()["open"]))
        self.score(content_id={**scan, "result": "match"})
        self.assertEqual(self.music()["status"], "FAIL")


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

def test_seal_references_a_large_frame_archive_and_still_refuses_a_large_document(title):
    root, repo = title
    d = synthetic_decision(root, repo)
    big = b"\0" * ((32 << 20) + 1)
    for name in ("frames.tar", "notes.txt"):
        x = put(root, "media/" + name, big)
        d["evidence_sha256"][x["path"]] = x["sha256"]
        d["decision_sha256"] = rg.decision_sha256(d)
        if name == "frames.tar":
            a = rg.seal_evidence(root, d)
            assert rg.verify_evidence_bundle(root, a) and a["media_references"] == 2
        else:
            with pytest.raises(rg.Refused, match="exceeds 32 MiB"):
                rg.seal_evidence(root, d)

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
