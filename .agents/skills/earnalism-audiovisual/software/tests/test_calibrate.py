"""Gate calibration on labelled evidence (hardening item 5): synthetic labels for the rules, the committed
scene 14 labels against the local production media when present."""
import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path

from eav import calibrate, cli, facegate, motiongate

try:
    from tests.test_facegate import face
    from tests.test_motiongate import N, write_clip
except ImportError:  # pragma: no cover
    from test_facegate import face
    from test_motiongate import N, write_clip

LABELS = calibrate.SKILL / "references" / "calibration" / "scene14-labels.json"
REPO = next(p for p in Path(__file__).resolve().parents if (p / "AGENTS.md").is_file())


class SyntheticLabels:
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.d = Path(tmp.name)
        saved = calibrate.CALIBRATION_DIR
        calibrate.CALIBRATION_DIR = self.d / "calibration"   # records go here, never into the skill's references
        self.addCleanup(setattr, calibrate, "CALIBRATION_DIR", saved)

    def item(self, gate, iid, path, verdict, **kw):
        return {"id": iid, "gate": gate, "path": path.name, "sha256": calibrate.sha256_file(path),
                "verdict": verdict, **kw}

    def labels(self, items, name="labels.json"):
        p = self.d / name
        p.write_text(json.dumps({"schema": calibrate.LABELS_SCHEMA, "items": items}), encoding="utf-8")
        return p

    def face_labels(self):
        bad, good = self.d / "f01s014-9p.png", self.d / "onepupil.png"
        face(right="two").save(bad)
        face().save(good)
        return [self.item("face", "face/f01s014-9p", bad, "fail"), self.item("face", "face/onepupil", good, "pass")]


class CalibrateTests(SyntheticLabels, unittest.TestCase):
    def test_calibration_never_accepts_a_missed_known_bad(self):
        """A proposal that drops 9p (here: a double-pupil separation no real double reaches) is refused, however
        few false alarms it has, and is never recorded."""
        items = self.face_labels()
        blind = {"double_min_sep": 99.0}
        res = calibrate.evaluate("face", items, blind, self.d)
        self.assertEqual((res["fn"], res["missed"]), (1, ["face/f01s014-9p"]))
        self.assertEqual(res["fp"], 0)                                     # fewer alarms cannot buy a miss
        p = calibrate.propose("face", items, self.d, grid={"double_min_sep": [99.0, 1.15]})
        self.assertEqual(p["thresholds"]["double_min_sep"], 1.15)
        self.assertEqual(p["refused"], [{"changed": {"double_min_sep": 99.0}, "missed": ["face/f01s014-9p"]}])
        with self.assertRaises(calibrate.CalibrationRefused) as cm:
            calibrate.propose("face", items, self.d, grid={"double_min_sep": [99.0]})
        self.assertIn("face/f01s014-9p", str(cm.exception))
        with self.assertRaises(calibrate.CalibrationRefused) as cm:
            calibrate.record("face", self.labels(items), blind, self.d)
        self.assertIn("face/f01s014-9p", str(cm.exception))
        self.assertFalse(calibrate.record_path("face").exists())

    def test_gate_records_calibrated_on_when_labels_pass(self):
        mp4 = write_clip(self.d / "smooth.mp4", range(N))
        bad = write_clip(self.d / "stutter.mp4", [i - (i % 4 == 3) for i in range(N)])
        labels = self.labels([self.item("motion", "motion/smooth", mp4, "pass"),
                              self.item("motion", "motion/stutter", bad, "fail")])
        before = motiongate.gate_clip(mp4, self.d / "g0")
        self.assertEqual((before["thresholds_calibrated"], before["calibrated_on"]), (False, None))
        doc = calibrate.record("motion", labels, None, self.d)
        sha = calibrate.sha256_file(labels)
        self.assertEqual((doc["calibrated_on"], doc["result"]), (sha, {"tp": 1, "fp": 0, "tn": 1, "fn": 0}))
        after = motiongate.gate_clip(mp4, self.d / "g1")
        self.assertEqual((after["thresholds_calibrated"], after["calibrated_on"]), (True, sha))
        written = json.loads((self.d / "g1" / "smooth.motion.json").read_text())
        self.assertEqual(written["calibrated_on"], sha)
        self.assertEqual(written["sha256"], calibrate.sha256_file(mp4))
        other = motiongate.check_clip(mp4, sheet=False, thresholds={"spike_rel": 9.0})   # other values: not calibrated
        self.assertFalse(calibrate.status("motion", {**motiongate.THRESHOLDS, "spike_rel": 9.0})["thresholds_calibrated"])
        self.assertTrue(other["pass"])
        labels.write_text(labels.read_text() + " ", encoding="utf-8")   # the labels changed: re-calibrate first
        self.assertFalse(motiongate.gate_clip(mp4, self.d / "g2")["thresholds_calibrated"])

    def test_face_gate_records_calibrated_on_too(self):
        labels = self.labels(self.face_labels())
        sha = calibrate.record("face", labels, None, self.d)["calibrated_on"]
        r = facegate.gate(self.d / "onepupil.png", self.d / "out")
        self.assertEqual((r["thresholds_calibrated"], r["calibrated_on"]), (True, sha))
        self.assertTrue(json.loads((self.d / "out" / "onepupil.face.json").read_text())["thresholds_calibrated"])

    def test_a_changed_gate_code_is_not_calibrated(self):
        """Final review Minor 3: the record pins the gate module's source; thresholds and labels alone are not
        enough once facegate.py or motiongate.py changes."""
        labels = self.labels(self.face_labels())
        doc = calibrate.record("face", labels, None, self.d)
        self.assertEqual(doc["code_sha256"], calibrate.sha256_file(facegate.__file__))
        self.assertTrue(calibrate.status("face", facegate.THRESHOLDS)["thresholds_calibrated"])
        real = calibrate.code_sha256
        try:   # the gate's code changed, its thresholds did not
            calibrate.code_sha256 = lambda gate: "0" * 64
            self.assertFalse(calibrate.status("face", facegate.THRESHOLDS)["thresholds_calibrated"])
            self.assertFalse(facegate.gate(self.d / "onepupil.png", self.d / "out")["thresholds_calibrated"])
        finally:
            calibrate.code_sha256 = real
        path = calibrate.record_path("face")
        for code in ("f" * 64, None):   # a record naming other code, or none (an older record), is not calibrated
            rec = {**doc, "code_sha256": code} if code else {k: v for k, v in doc.items() if k != "code_sha256"}
            path.write_text(json.dumps(rec), encoding="utf-8")
            self.assertFalse(calibrate.status("face", facegate.THRESHOLDS)["thresholds_calibrated"], code)
        mp4 = write_clip(self.d / "smooth.mp4", range(N))
        bad = write_clip(self.d / "stutter.mp4", [i - (i % 4 == 3) for i in range(N)])
        mdoc = calibrate.record("motion", self.labels([self.item("motion", "motion/smooth", mp4, "pass"),
                                                       self.item("motion", "motion/stutter", bad, "fail")], "m.json"),
                                None, self.d)
        self.assertEqual(mdoc["code_sha256"], calibrate.sha256_file(motiongate.__file__))
        self.assertTrue(calibrate.status("motion", motiongate.THRESHOLDS)["thresholds_calibrated"])
        calibrate.record_path("motion").write_text(json.dumps({**mdoc, "code_sha256": "f" * 64}), encoding="utf-8")
        self.assertFalse(motiongate.gate_clip(mp4, self.d / "g")["thresholds_calibrated"])

    def test_frames_scope_a_label_and_a_review_is_a_false_alarm(self):
        mp4 = write_clip(self.d / "jump.mp4", range(N), shifts={20: 100})   # a clear jump at frame 20
        items = [self.item("motion", "motion/jump@20", mp4, "fail", frames=[20, 20]),
                 self.item("motion", "motion/jump@40", mp4, "pass", frames=[35, 45])]
        res = calibrate.evaluate("motion", items, None, self.d)
        self.assertEqual({k: res[k] for k in ("tp", "fp", "tn", "fn")}, {"tp": 1, "fp": 0, "tn": 1, "fn": 0})
        wrong = calibrate.evaluate("motion", [self.item("motion", "motion/jump@40", mp4, "fail", frames=[35, 45])],
                                   None, self.d)
        self.assertEqual(wrong["missed"], ["motion/jump@40"])               # caught elsewhere is not caught there
        glow = self.d / "glow.png"
        face(glow=True).save(glow)
        res = calibrate.evaluate("face", [self.item("face", "face/glow", glow, "pass")], None, self.d)
        self.assertEqual((res["fp"], res["false_alarms"]), (1, ["face/glow"]))

    def test_missing_or_changed_evidence_is_never_calibrated(self):
        items = self.face_labels()
        (self.d / "onepupil.png").write_bytes(b"changed")
        res = calibrate.evaluate("face", items, None, self.d)
        self.assertEqual(res["unavailable"], ["face/onepupil"])
        with self.assertRaises(calibrate.CalibrationRefused):
            calibrate.record("face", self.labels(items), None, self.d)
        bad = self.d / "bad.json"
        bad.write_text(json.dumps({"schema": calibrate.LABELS_SCHEMA, "items": [{"id": "x", "gate": "face"}]}))
        with self.assertRaises(calibrate.CalibrationRefused):
            calibrate.load_labels(bad)
        bad.write_text("[]")
        with self.assertRaises(calibrate.CalibrationRefused):
            calibrate.load_labels(bad)

    def test_cli_calibrate_evaluates_and_records(self):
        labels = self.labels(self.face_labels())
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            code = cli.main(["calibrate", "--gate", "face", "--labels", str(labels), "--base", str(self.d)])
        self.assertEqual(code, 0, buf.getvalue())
        self.assertIn("tp 1, fp 0, tn 1, fn 0", buf.getvalue())
        self.assertFalse(calibrate.record_path("face").exists())            # evaluating records nothing
        with contextlib.redirect_stdout(io.StringIO()):
            code = cli.main(["calibrate", "--gate", "face", "--labels", str(labels), "--base", str(self.d), "--record"])
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(calibrate.record_path("face").read_text())["calibrated_on"],
                         calibrate.sha256_file(labels))
        (self.d / "f01s014-9p.png").write_bytes((self.d / "onepupil.png").read_bytes())   # the known-bad file changed
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            code = cli.main(["calibrate", "--gate", "face", "--labels", str(labels), "--base", str(self.d)])
        self.assertEqual(code, 5, buf.getvalue())
        self.assertIn("NOT AVAILABLE", buf.getvalue())


@unittest.skipUnless((REPO / "production" / "audiovisual" / "bicharak").is_dir(),
                     "scene 14 evidence is local production media")
class SceneFourteenCalibrationTests(unittest.TestCase):
    """The committed labels: every known-bad item is caught, and the committed records hold for the gates' current
    thresholds (so a gate run says calibrated_on, on this evidence only)."""

    def test_both_gates_miss_nothing_on_the_scene_14_labels(self):
        items, sha = calibrate.load_labels(LABELS)
        for gate in calibrate.GATES:
            res = calibrate.evaluate(gate, items, None, REPO)
            if res["unavailable"]:
                self.skipTest(f"local media missing: {res['unavailable']}")
            self.assertEqual((res["fn"], res["missed"]), (0, []), gate)
            rec = json.loads(calibrate.record_path(gate).read_text())
            self.assertEqual(rec["calibrated_on"], sha, gate)
            self.assertEqual(rec["code_sha256"], calibrate.code_sha256(gate), gate)
            self.assertEqual(rec["result"], {k: res[k] for k in ("tp", "fp", "tn", "fn")}, gate)
        self.assertTrue(calibrate.status("face", facegate.THRESHOLDS)["thresholds_calibrated"])
        self.assertTrue(calibrate.status("motion", motiongate.THRESHOLDS)["thresholds_calibrated"])


if __name__ == "__main__":
    unittest.main()
