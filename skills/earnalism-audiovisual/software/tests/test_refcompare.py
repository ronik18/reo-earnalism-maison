"""refcompare: the record of an attribute-based reference comparison and its checker (eav/refcompare.py).

Every test builds its contract and files in a temporary folder; no reference pack, network or paid call."""
import contextlib
import copy
import hashlib
import io
import json
import tempfile
import unittest
from pathlib import Path

from eav import cli, prove, refcompare, sections

REF = {"id": "R02", "teaches": "the look of a cloud deck"}
ATTRS = [{"name": "cloud texture", "mandatory": True, "needs_motion": False},
         {"name": "terminator light", "mandatory": True, "needs_motion": False},
         {"name": "cloud drift", "mandatory": False, "needs_motion": True}]
FRAMING = "the film's own full-disc shot of Earth from the Moon"


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def contract() -> dict:
    return {"requirements": [sections.attribute_requirement(REF, ATTRS, FRAMING),
                             {"id": "R-ref-R01", "area": "reference", "kind": "subjective", "mandatory": True,
                              "text": "x", "threshold": sections.REFERENCE_THRESHOLD,
                              "procedure": sections.REFERENCE_PROCEDURE}]}


class Base(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.video = b"video bytes"
        (self.root / "shot.mp4").write_bytes(self.video)
        (self.root / "frame.png").write_bytes(b"png bytes")
        self.contract = contract()

    def record(self, files=("shot.mp4",), verdicts=("COMPARABLE", "COMPARABLE", "COMPARABLE")) -> dict:
        data = {"shot.mp4": self.video, "frame.png": b"png bytes"}
        return {"requirement": "R-ref-R02", "reference": {"id": "R02", "sha256": "ab" * 32}, "comparison": "attributes",
                "subject": [{"file": f, "sha256": sha(data[f]), "shots": ["s1"]} for f in files], "framing": FRAMING,
                "reviewer": {"role": "independent reviewer", "independent": True, "maker": False},
                "attributes": [{"name": a["name"], "verdict": v, "evidence": "seen at 00:04", "cannot_assess_reason": ""}
                               for a, v in zip(ATTRS, verdicts)],
                "verdict": refcompare.derive(ATTRS, dict(zip([a["name"] for a in ATTRS], verdicts))),
                "at": "2026-12-18T10:00:00Z"}

    def problems(self, record=None, root=True):
        return refcompare.check(record or self.record(), self.contract, self.root if root else None)

    def refused(self, match, record, root=True):
        got = self.problems(record, root)
        self.assertTrue(any(match in p for p in got), got)


class Sound(Base):
    def test_a_sound_record_passes_and_the_requirement_is_a_sound_contract_row(self):
        self.assertEqual(self.problems(), [])
        self.assertTrue(refcompare.passes("COMPARABLE") and refcompare.passes("EXCEEDS"))
        self.assertFalse(refcompare.passes("BELOW") or refcompare.passes("INSUFFICIENT EVIDENCE"))
        self.assertEqual(prove._comparison_problems(self.contract["requirements"][0]), [])


class Derivation(Base):
    def test_the_overall_verdict_is_derived(self):
        names = [a["name"] for a in ATTRS]
        d = lambda *v: refcompare.derive(ATTRS, dict(zip(names, v)))
        self.assertEqual(d("EXCEEDS", "BELOW", "EXCEEDS"), "BELOW")
        self.assertEqual(d("EXCEEDS", "INSUFFICIENT EVIDENCE", "BELOW"), "BELOW")
        self.assertEqual(d("EXCEEDS", "INSUFFICIENT EVIDENCE", "EXCEEDS"), "INSUFFICIENT EVIDENCE")
        self.assertEqual(d("EXCEEDS", "EXCEEDS", "INSUFFICIENT EVIDENCE"), "EXCEEDS")   # optional attribute may be unassessed
        self.assertEqual(d("EXCEEDS", "COMPARABLE", "EXCEEDS"), "COMPARABLE")
        self.assertEqual(d("EXCEEDS", "EXCEEDS", "COMPARABLE"), "EXCEEDS")

    def test_a_stated_verdict_that_differs_from_the_derived_one_is_refused(self):
        r = self.record(verdicts=("EXCEEDS", "BELOW", "EXCEEDS"))
        r["verdict"] = "COMPARABLE"
        self.refused("is not the derived verdict BELOW", r)
        r = self.record(verdicts=("COMPARABLE", "COMPARABLE", "COMPARABLE"))
        r["verdict"] = "EXCEEDS"
        self.refused("never asserted", r)


class Attributes(Base):
    def test_a_missing_and_an_extra_attribute_are_refused(self):
        r = self.record()
        del r["attributes"][2]
        self.refused("'cloud drift' of the requirement is missing", r)
        r = self.record()
        r["attributes"].append({"name": "grain", "verdict": "COMPARABLE", "evidence": "e"})
        self.refused("'grain' is not one the requirement names", r)

    def test_a_verdict_word_outside_the_four_is_refused(self):
        r = self.record()
        r["attributes"][0]["verdict"] = "GOOD"
        self.refused("'GOOD' is not one of", r)

    def test_a_verdict_without_evidence_is_refused(self):
        r = self.record()
        r["attributes"][1]["evidence"] = "  "
        self.refused("needs evidence", r)

    def test_insufficient_evidence_needs_a_reason(self):
        r = self.record(verdicts=("COMPARABLE", "INSUFFICIENT EVIDENCE", "COMPARABLE"))
        self.refused("needs a cannot_assess_reason", r)
        r["attributes"][1]["cannot_assess_reason"] = "the terminator is out of frame"
        self.assertEqual(self.problems(r), [])
        self.assertEqual(r["verdict"], "INSUFFICIENT EVIDENCE")

    def test_a_motion_attribute_cannot_pass_on_stills_alone(self):
        r = self.record(files=("frame.png",))
        self.refused("needs motion and every subject file is a still", r)
        r = self.record(files=("frame.png",), verdicts=("COMPARABLE", "COMPARABLE", "INSUFFICIENT EVIDENCE"))
        r["attributes"][2]["cannot_assess_reason"] = "a still shows no motion"
        self.assertEqual(self.problems(r), [])
        r = self.record(files=("frame.png", "shot.mp4"))      # one video among the stills is motion evidence
        self.assertEqual(self.problems(r), [])


class Subject(Base):
    def test_a_changed_file_is_refused_and_a_missing_one_is_not_skipped(self):
        (self.root / "shot.mp4").write_bytes(b"another take")
        self.refused("sha256 differs", self.record())
        (self.root / "shot.mp4").unlink()
        self.refused("is missing", self.record())
        self.assertEqual(self.problems(root=False), [])      # hashes are re-read only when asked

    def test_framing_must_be_named_and_match_the_contract(self):
        r = self.record()
        r["framing"] = ""
        self.refused("framing is empty", r)
        r["framing"] = "a matched view of the reference"
        self.refused("framing differs", r)


class Reviewer(Base):
    def test_the_reviewer_must_be_independent_and_not_the_maker(self):
        r = self.record()
        r["reviewer"]["independent"] = False
        self.refused("independent: true", r)
        r = self.record()
        r["reviewer"]["maker"] = True
        self.refused("maker: false", r)
        r = self.record()
        del r["reviewer"]["maker"]
        self.refused("maker: false", r)
        r = self.record()
        r["reviewer"] = {"independent": True, "maker": False}
        self.refused("name or a role", r)


class Method(Base):
    def test_a_matched_view_requirement_refuses_an_attribute_record(self):
        r = self.record()
        r["requirement"], r["reference"]["id"] = "R-ref-R01", "R01"
        self.refused("compares at a matched view", r)

    def test_an_unknown_requirement_and_a_foreign_reference_are_refused(self):
        r = self.record()
        r["requirement"] = "R-ref-R99"
        self.refused("no requirement", r)
        r = self.record()
        r["reference"]["id"] = "R01"
        self.refused("is not the reference of requirement", r)

    def test_the_record_holds_no_description_of_the_reference(self):
        for key in ("description", "notes"):
            r = self.record()
            r["reference"][key] = "a bright blue disc"
            self.refused(f"{key!r} is refused", r)


class Command(Base):
    def run_cli(self, record):
        (self.root / "record.json").write_text(json.dumps(record), encoding="utf-8")
        (self.root / "contract.json").write_text(json.dumps(self.contract), encoding="utf-8")
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = cli.main(["ref-compare", "check", str(self.root / "record.json"), "--contract",
                             str(self.root / "contract.json"), "--root", str(self.root)])
        return code, out.getvalue()

    def test_the_command_reports_the_verdict_or_every_problem(self):
        code, out = self.run_cli(self.record())
        self.assertEqual(code, 0)
        self.assertIn("verdict COMPARABLE (passes)", out)
        self.assertNotIn("Next:", out)
        bad = self.record()
        bad["reviewer"]["independent"] = False
        code, out = self.run_cli(bad)
        self.assertEqual(code, 1)
        self.assertIn("independent: true", out)

    def test_an_unreadable_record_is_a_stop(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = cli.main(["ref-compare", "check", str(self.root / "none.json"), "--contract",
                             str(self.root / "none.json"), "--root", str(self.root)])
        self.assertEqual(code, 2)
        self.assertIn("STOP:", out.getvalue())


if __name__ == "__main__":
    unittest.main()
