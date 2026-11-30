"""eav scene-voice (owner decision C, 30 Nov 2026): the films of the live titles use the owner-approved Parler
narration. `_approved_take_set` is the gate: only the film's current narration, freshly scored at 80 or more on the
actual takes (redone units included), whose quality json, owner's record line and narration-only approval all name
exactly that take set."""
import hashlib
import json
import subprocess
import unittest
from unittest import mock

from eav import cli, quality
from eav.record import Record
from tests import test_narration_bundle, test_quality
from tests.test_cli import run


class ApprovedTakeSetTests(unittest.TestCase):
    setUp = test_quality.GateTests.setUp
    init_and_plan = test_quality.GateTests.init_and_plan
    cast_doc = test_quality.GateTests.cast_doc
    write_cast = test_quality.GateTests.write_cast
    job_json = test_quality.GateTests.job_json
    build = test_quality.GateTests.build
    fake_outputs = test_quality.GateTests.fake_outputs
    imported = test_quality.GateTests.imported
    scored = test_narration_bundle.NarrationOnlyTests.scored
    approve = test_narration_bundle.NarrationOnlyTests.approve

    # ---------------------------------------------------------------- helpers
    def gate(self, job_id="narration-x1", film=1):
        return cli._approved_take_set(Record.load(self.root), job_id, film)

    def refused(self, job_id="narration-x1"):
        with self.assertRaises(cli.Stop) as e:
            self.gate(job_id)
        return e.exception

    def edit_record(self, fn):
        path = self.root / "record.json"
        data = json.loads(path.read_text(encoding="utf-8"))
        fn(data)
        path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")

    @staticmethod
    def retake(folder, key):
        """Voice `key` of a fake output folder again at another pitch (same length), manifest updated."""
        wav = folder / f"{key}.wav"
        seconds = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of",
                                        "csv=p=0", str(wav)], capture_output=True, text=True, check=True).stdout)
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", f"sine=f=611:d={seconds}:r=24000",
                        "-ac", "1", str(wav)], check=True)
        man = json.loads((folder / "manifest.json").read_text(encoding="utf-8"))
        man["outputs"][wav.name] = hashlib.sha256(wav.read_bytes()).hexdigest()
        (folder / "manifest.json").write_text(json.dumps(man), encoding="utf-8")

    def current_digest(self):
        rec = Record.load(self.root)
        job = cli._find(rec, "narration-x1")
        rows, _ = cli._job_units(rec, job)
        return cli._takes_digest(cli._takes_sha256(rec, job, list(rows), actual=True))

    # ---------------------------------------------------------------- tests
    def test_returns_the_approved_take_set(self):
        self.imported()
        self.approve()
        d = self.scored()
        got = self.gate()
        self.assertEqual(got["job"]["job_id"], "narration-x1")
        self.assertEqual(got["digest"], d["takes_set_sha256"])
        self.assertEqual(got["digest"], self.current_digest())
        self.assertEqual(got["score"], d["score"])
        self.assertEqual(got["quality_path"], self.root / "quality" / "narration-x1.json")

    def test_refuses_a_redo_job_named_directly(self):
        keys, _ = self.imported(score_on_import=False)
        with mock.patch.object(quality, "score_narration",
                               side_effect=lambda *a, **k: test_quality.low_result(keys)):
            code, out = run("score", "narration-x1", "--root", self.root, "--rates", self.rates, "--redo")
        self.assertEqual(code, 0, out)
        self.assertIn("Built narration redo job narration-x1-u1", out)
        e = self.refused("narration-x1-u1")
        self.assertIn("current narration", str(e))
        self.assertIn("narration-x1", str(e))
        self.assertEqual(e.code, 2)
        e = self.refused("narration-nope")
        self.assertIn("current narration", str(e))

    def test_refuses_stale_score(self):
        self.imported()
        self.approve()
        wav = sorted((self.root / "narration" / "narration-x1").glob("*.wav"))[0]
        wav.write_bytes(wav.read_bytes()[:-200] + b"\0" * 200)
        e = self.refused()
        self.assertIn("stale", str(e))
        self.assertEqual(e.code, 2)

    def test_refuses_score_below_80(self):
        self.imported()
        self.approve()

        def low(data):
            ev = [e for e in data["events"] if e["stage"] == "quality" and e["result"] == "scored"][-1]
            ev["detail"]["score"] = 79.0
        self.edit_record(low)
        e = self.refused()
        self.assertEqual(e.code, 5)
        self.assertIn("79.0", str(e))

    def test_refuses_quality_json_of_other_takes(self):
        self.imported()
        self.approve()
        path = self.root / "quality" / "narration-x1.json"
        doc = json.loads(path.read_text(encoding="utf-8"))
        doc["takes_set_sha256"] = "0" * 64
        path.write_text(json.dumps(doc), encoding="utf-8")
        e = self.refused()
        self.assertIn("quality", str(e))
        self.assertIn("quality/narration-x1.json", str(e))
        self.assertEqual(e.code, 2)

    def test_refuses_without_owner_line(self):
        self.imported()
        self.approve(line=False)
        e = self.refused()
        self.assertIn(self.scored()["takes_set_sha256"][:12], str(e))
        self.assertIn("narration-x1", str(e))

    def test_refuses_without_owner_record(self):
        self.imported()
        self.approve()
        (self.d / "docs" / "OWNER_TASKS.md").unlink()
        e = self.refused()
        self.assertIn("docs/OWNER_TASKS.md", str(e))

    def test_refuses_narration_only_approval_of_other_takes(self):
        self.imported()
        self.approve(digest="f" * 64)
        # the owner's line names the current prefix; only the approval file names other takes
        owner = self.d / "docs" / "OWNER_TASKS.md"
        digest = self.scored()["takes_set_sha256"]
        owner.write_text(f"- Approve all: narration-x1 takes {digest[:12]}\n", encoding="utf-8")
        e = self.refused()
        self.assertIn("narration-only-approval.json", str(e))
        self.assertIn(digest, str(e))

    def test_approval_file_is_optional(self):
        self.imported()
        self.approve()
        (self.root / "maison" / "narration-only-approval.json").unlink()
        self.assertEqual(self.gate()["digest"], self.scored()["takes_set_sha256"])

    def test_honours_replaced_units(self):
        keys, _ = self.imported(score_on_import=False)
        before = self.current_digest()
        with mock.patch.object(quality, "score_narration",
                               side_effect=lambda *a, **k: test_quality.low_result(keys)):
            code, out = run("score", "narration-x1", "--root", self.root, "--rates", self.rates, "--redo")
        self.assertEqual(code, 0, out)
        folder = self.fake_outputs("narration-x1-u1")
        self.retake(folder, keys[0])   # a new take: other bytes than the take it replaces
        code, out = run("import", "narration-x1-u1", "--root", self.root, "--from", folder, "--units", 0.5)
        self.assertEqual(code, 0, out)
        rec = Record.load(self.root)
        self.assertEqual(sorted(cli._replacements(rec, cli._find(rec, "narration-x1"))), sorted(keys[:2]))
        code, out = run("score", "narration-x1", "--root", self.root)
        self.assertEqual(code, 0, out)
        self.approve()
        got = self.gate()
        rec = Record.load(self.root)
        job = cli._find(rec, "narration-x1")
        takes = cli._takes_sha256(rec, job, keys, actual=True)
        redo_take = self.root / "narration" / "narration-x1-u1" / f"{keys[0]}.wav"
        self.assertEqual(takes[keys[0]], hashlib.sha256(redo_take.read_bytes()).hexdigest())
        self.assertEqual(got["digest"], cli._takes_digest(takes))
        self.assertNotEqual(got["digest"], before)

    # ---------------------------------------------------------------- fix round 1 (review minors 5-7)
    def test_refuses_a_title_without_the_expressive_layer(self):
        units = self.init_and_plan()
        self.write_cast(self.cast_doc(units, tone=False))
        code, out = run("job", "narration", "--root", self.root, "--rates", self.rates, "--job-id", "narration-x1")
        self.assertEqual(code, 0, out)
        folder = self.fake_outputs("narration-x1")
        code, out = run("import", "narration-x1", "--root", self.root, "--from", folder, "--units", 0.5)
        self.assertEqual(code, 0, out)
        e = self.refused()
        self.assertIn("not an expressive narration", str(e))
        self.assertEqual(e.code, 2)

    def test_refuses_an_unreadable_quality_json(self):
        self.imported()
        self.approve()
        (self.root / "quality" / "narration-x1.json").write_text("{not json", encoding="utf-8")
        e = self.refused()
        self.assertEqual(e.code, 2)

    def test_owner_line_of_another_job_id_does_not_count(self):
        self.imported()
        self.approve()
        digest = self.scored()["takes_set_sha256"]
        (self.d / "docs" / "OWNER_TASKS.md").write_text(
            f"- Approve all: narration-x1-u1 takes {digest[:12]}\n", encoding="utf-8")
        e = self.refused()
        self.assertIn("has no line naming narration-x1", str(e))
