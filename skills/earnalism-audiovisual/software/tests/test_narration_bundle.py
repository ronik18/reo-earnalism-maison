"""bundle-audio --narration-only (owner decision 29 Nov 2026): owner-approved narration goes on
Listen without films, qc or a score bed. Only the film/qc precondition is waived: the narration
score gate (fresh, >= 80, on the actual takes), the exact-takes approval, the suspect-truncation
gate and the exact-text check all stay; --accept-score and a score bed are refused."""
import hashlib
import json
import subprocess
import unittest
from unittest import mock

from eav import cli, narration_bundle, quality
from eav.record import Record
from tests import test_quality
from tests.test_cli import run


class NarrationOnlyTests(unittest.TestCase):
    setUp = test_quality.GateTests.setUp
    init_and_plan = test_quality.GateTests.init_and_plan
    cast_doc = test_quality.GateTests.cast_doc
    write_cast = test_quality.GateTests.write_cast
    job_json = test_quality.GateTests.job_json
    build = test_quality.GateTests.build
    fake_outputs = test_quality.GateTests.fake_outputs
    imported = test_quality.GateTests.imported

    # ---------------------------------------------------------------- helpers
    def scored(self):
        """The latest quality/scored event of narration-x1."""
        return [e["detail"] for e in Record.load(self.root).data["events"]
                if e["stage"] == "quality" and e["result"] == "scored"][-1]

    def approve(self, digest=None, score=None, line=True):
        """Write maison/narration-only-approval.json for narration-x1 and the owner's record
        (docs/OWNER_TASKS.md above the root) with, unless line=False, the job id and prefix."""
        d = self.scored()
        digest = d["takes_set_sha256"] if digest is None else digest
        score = d["score"] if score is None else score
        doc = {"schema": narration_bundle.APPROVAL_SCHEMA, "edition_slug": Record.load(self.root).data["title_slug"],
               "jobs": [{"job_id": "narration-x1", "takes_set_sha256": digest, "score": score}],
               "narration_approval": {"quote": "Approve all", "recorded_in": "docs/OWNER_TASKS.md"},
               "release_decision": {"quote": "Go with second", "option": "bundle-audio has a narration-only "
                                    "mode, without the background music, so Listen could go out sooner; "
                                    "that changes the order the toolkit enforces",
                                    "recorded_in": "docs/OWNER_TASKS.md"},
               "by": "owner (Earnalism)", "at": "2026-11-29"}
        path = self.root / "maison" / narration_bundle.APPROVAL_FILE
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(doc, ensure_ascii=False), encoding="utf-8")
        owner = self.d / "docs" / "OWNER_TASKS.md"
        owner.parent.mkdir(parents=True, exist_ok=True)
        owner.write_text("# Owner tasks\n\n"
                         + (f"- Approve all: narration-x1 takes {digest[:12]} (score {score})\n" if line
                            else "- Approve all: the narrations\n"), encoding="utf-8")
        return path

    def bundle(self, *extra):
        return run("bundle-audio", "--root", self.root, "--out", self.d / "b", "--narration-only", *extra)

    def no_film_events(self):
        stages = {e["stage"] for e in Record.load(self.root).data["events"]}
        self.assertFalse(stages & {"film", "qc"})

    # ---------------------------------------------------------------- tests
    def test_builds_without_films_or_qc(self):
        self.imported()
        self.no_film_events()
        path = self.approve()
        digest = self.scored()["takes_set_sha256"]
        code, out = self.bundle()
        self.assertEqual(code, 0, out)
        b = self.d / "b"
        self.assertTrue((b / "unit-001.mp3").is_file())
        self.assertTrue((b / "timing.json").is_file())
        self.assertEqual(sorted(p.name for p in b.iterdir()),
                         sorted(["timing.json"] + [p.name for p in b.glob("unit-*.mp3")]))
        prov = json.loads((b / "timing.json").read_text())["provenance"]["units"]
        for u in prov.values():
            self.assertEqual(u["mastered_with"], "eav.mix.master")
            self.assertIsNone(u["score_sha256"])
        draft_path = self.root / "maison" / cli.EVIDENCE_DRAFT
        draft = json.loads(draft_path.read_text())
        self.assertIs(draft["dry_narration"], True)
        self.assertIsNone(draft["music"])
        self.assertIsNone(draft["owner_approval"])
        rel = draft["narration_only_release"]
        self.assertEqual(rel["approval_file"], "maison/narration-only-approval.json")
        self.assertEqual(rel["approval_sha256"], hashlib.sha256(path.read_bytes()).hexdigest())
        self.assertEqual(rel["jobs"][0]["job_id"], "narration-x1")
        self.assertEqual(rel["jobs"][0]["takes_set_sha256"], digest)
        self.assertIs(rel["films_required"], False)
        self.assertIsNone(rel["score_bed"])
        self.assertEqual(rel["decision"], "Go with second")
        rec = Record.load(self.root)
        art = [a for a in rec.data["artifacts"] if a["kind"] == "evidence_draft"][-1]
        self.assertIs(art["meta"]["narration_only"], True)
        self.assertEqual(art["sha256"], hashlib.sha256(draft_path.read_bytes()).hexdigest())
        ev = rec.data["events"][-1]
        self.assertEqual((ev["stage"], ev["result"]), ("bundle_audio", "narration_only"))
        self.assertEqual(ev["detail"]["approval_sha256"], rel["approval_sha256"])
        self.assertEqual(ev["detail"]["audio_sha256"], draft["audio_sha256"])
        self.assertEqual(ev["detail"]["jobs"], rel["jobs"])
        self.assertEqual(ev["detail"]["suspect_truncated"], [])
        self.assertIn("Maison audio:", out)
        self.no_film_events()

    def test_refuses_without_approval_file(self):
        self.imported()
        code, out = self.bundle()
        self.assertEqual(code, 2, out)
        self.assertIn("maison/narration-only-approval.json", out)
        self.assertFalse((self.d / "b").exists())

    def test_refuses_approval_of_other_takes(self):
        self.imported()
        self.approve(digest="0" * 64)
        code, out = self.bundle()
        self.assertEqual(code, 2, out)
        self.assertIn("takes_set_sha256", out)
        self.assertFalse((self.d / "b").exists())
        # a prefix of the right digest is not the full digest
        self.approve(digest=self.scored()["takes_set_sha256"][:12])
        self.assertEqual(self.bundle()[0], 2)
        self.approve()
        wav = self.root / "narration" / "narration-x1" / sorted(
            p.name for p in (self.root / "narration" / "narration-x1").glob("*.wav"))[0]
        wav.write_bytes(wav.read_bytes()[:-200] + b"\0" * 200)
        code, out = self.bundle()
        self.assertEqual(code, 2, out)
        self.assertIn("other takes than the current ones", out)
        self.assertFalse((self.d / "b").exists())

    def test_refuses_wrong_score_slug_or_jobs(self):
        self.imported()
        path = self.approve(score=self.scored()["score"] - 1)
        self.assertEqual(self.bundle()[0], 2)
        for change in (lambda d: d.update(edition_slug="another"),
                       lambda d: d.update(schema="x"),
                       lambda d: d["jobs"].append(dict(d["jobs"][0], job_id="narration-x2")),
                       lambda d: d.update(jobs=[])):
            path = self.approve()
            doc = json.loads(path.read_text())
            change(doc)
            path.write_text(json.dumps(doc), encoding="utf-8")
            code, out = self.bundle()
            self.assertEqual(code, 2, out)
            self.assertFalse((self.d / "b").exists())

    def test_refuses_prefix_missing_from_owner_record(self):
        self.imported()
        self.approve(line=False)
        code, out = self.bundle()
        self.assertEqual(code, 2, out)
        self.assertIn("docs/OWNER_TASKS.md", out)
        self.assertFalse((self.d / "b").exists())

    def test_score_below_gate_refused_even_when_approved(self):
        keys, _ = self.imported(score_on_import=False)
        with mock.patch.object(quality, "score_narration",
                               side_effect=lambda *a, **k: test_quality.low_result(keys)):
            self.assertEqual(run("score", "narration-x1", "--root", self.root)[0], 0)
        self.approve()
        code, out = self.bundle()
        self.assertEqual(code, 5, out)
        self.assertIn("below 80", out)
        self.assertFalse((self.d / "b").exists())
        code, out = self.bundle("--accept-score", "62.5")
        self.assertEqual(code, 2, out)
        self.assertIn("no accepted score", out)
        self.assertEqual([e for e in Record.load(self.root).data["events"]
                          if e["stage"] == "quality" and e["result"] == "accepted"], [])

    def test_refuses_unscored_takes(self):
        self.imported(score_on_import=False)
        code, out = self.bundle()
        self.assertEqual(code, 2, out)
        self.assertIn("score narration-x1", out)

    def test_refuses_score_bed_options(self):
        self.imported()
        self.approve()
        for extra in (("--score-dir", self.d / "x"), ("--score-route", "vcsl")):
            code, out = self.bundle(*extra)
            self.assertEqual(code, 2, out)
            self.assertIn("no score bed", out)
            self.assertFalse((self.d / "b").exists())

    def test_refuses_a_non_empty_out(self):
        self.imported()
        self.approve()
        (self.d / "b").mkdir()
        (self.d / "b" / "x").write_text("x")
        code, out = self.bundle()
        self.assertEqual(code, 2, out)
        self.assertIn("not empty", out)

    def test_suspect_truncated_still_needs_accept_qc(self):
        units, _, job, _ = self.build()
        folder = self.fake_outputs("narration-x1")
        # one plain (single-voice) unit of >= 40 characters came back far too fast: cut off
        row = next(u for u in job["units"] if not u.get("segments") and len(u["text"]) >= 60)
        key = row["unit_key"]
        wav = folder / f"{key}.wav"
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "sine=f=300:d=0.3:r=24000",
                        "-ac", "1", str(wav)], check=True)
        man = json.loads((folder / "manifest.json").read_text())
        man["outputs"][wav.name] = hashlib.sha256(wav.read_bytes()).hexdigest()
        (folder / "manifest.json").write_text(json.dumps(man), encoding="utf-8")
        with mock.patch.object(cli, "_import_quality"):
            code, out = run("import", "narration-x1", "--root", self.root, "--from", folder, "--units", 0.5)
        self.assertEqual(code, 0, out)
        # the signal score of such a take is below the gate; a passing score isolates the truncation gate
        keys = [u["unit_key"] for u in job["units"]]
        with mock.patch.object(quality, "score_narration",
                               side_effect=lambda *a, **k: test_quality.low_result(keys, 90.0, [])):
            self.assertEqual(run("score", "narration-x1", "--root", self.root)[0], 0)
        self.assertTrue(quality.passed(self.scored()["score"]), self.scored())
        self.approve()
        code, out = self.bundle()
        self.assertEqual(code, 5, out)
        self.assertIn("suspect_truncated", out)
        self.assertIn(f"--accept-qc {key}", out)
        self.assertFalse((self.d / "b").exists())
        code, out = self.bundle("--accept-qc", "f99s999-001")
        self.assertNotEqual(code, 0)
        self.assertIn("not narration units", out)
        self.assertFalse((self.d / "b").exists())
        code, out = self.bundle("--accept-qc", key)
        self.assertEqual(code, 0, out)
        ev = Record.load(self.root).data["events"][-1]
        self.assertEqual((ev["stage"], ev["result"]), ("bundle_audio", "narration_only"))
        self.assertEqual(ev["detail"]["qc_accepted"], [key])
        self.assertEqual([s["unit_key"] for s in ev["detail"]["suspect_truncated"]], [key])

    def score_with(self, keys, flagged):
        """Score narration-x1 at 90 (passing) with these flagged lines."""
        result = {**test_quality.low_result(keys, 90.0, []), "flagged": flagged}
        with mock.patch.object(quality, "score_narration", side_effect=lambda *a, **k: json.loads(json.dumps(result))):
            self.assertEqual(run("score", "narration-x1", "--root", self.root)[0], 0)
        self.assertTrue(quality.passed(self.scored()["score"]), self.scored())

    def test_score_flagged_silent_or_cut_off_line_needs_accept_qc(self):
        keys, _ = self.imported(score_on_import=False)
        silent, other = keys[0], keys[1]
        self.score_with(keys, [
            {"unit_key": silent, "voice": "Arnav", "chars": 50, "rate": 0.0, "action": "redo",
             "flags": [{"category": "truncation", "detail": "no speech"}]},
            {"unit_key": other, "voice": "Arnav", "chars": 50, "rate": 6.1, "action": "redo",
             "flags": [{"category": "pacing", "detail": "dragging or extra sound: 6.1 chars/s vs 12.0"}]}])
        self.approve()
        code, out = self.bundle()
        self.assertEqual(code, 5, out)
        self.assertIn("QC failure", out)
        self.assertIn(silent, out)
        self.assertNotIn(other, out.split("QC failure", 1)[1])   # a pacing flag alone is not refused here
        self.assertIn(f"--accept-qc {silent}", out)
        self.assertFalse((self.d / "b").exists())
        code, out = self.bundle("--accept-qc", other)   # accepting another unit does not cover it
        self.assertNotEqual(code, 0, out)
        self.assertFalse((self.d / "b").exists())
        code, out = self.bundle("--accept-qc", silent)
        self.assertEqual(code, 0, out)
        ev = Record.load(self.root).data["events"][-1]
        self.assertEqual((ev["stage"], ev["result"]), ("bundle_audio", "narration_only"))
        self.assertEqual(ev["detail"]["qc_accepted"], [silent])
        self.assertEqual(ev["detail"]["score_truncated"], [silent])

    def test_plain_dry_still_needs_films(self):
        self.imported()
        self.approve()
        code, out = run("bundle-audio", "--root", self.root, "--out", self.d / "b", "--dry")
        self.assertNotEqual(code, 0, out)
        self.assertIn("qc", out)
        self.assertFalse((self.d / "b").exists())


if __name__ == "__main__":
    unittest.main()
