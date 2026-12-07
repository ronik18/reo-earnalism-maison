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

    def test_calibrate_record_keeps_provenance(self):
        """facegate.calibration_note() reads "provenance" from the record; a re-record must not drop it."""
        labels = self.labels(self.face_labels())
        calibrate.record("face", labels, None, self.d)
        path = calibrate.record_path("face")
        doc = json.loads(path.read_text(encoding="utf-8"))
        doc["provenance"] = "the owner's calibration evidence note"
        path.write_text(json.dumps(doc), encoding="utf-8")
        again = calibrate.record("face", labels, None, self.d)
        self.assertEqual(again["provenance"], "the owner's calibration evidence note")
        self.assertEqual(json.loads(path.read_text(encoding="utf-8"))["provenance"], "the owner's calibration evidence note")
        fresh = self.d / "fresh.json"
        self.assertNotIn("provenance", calibrate.record("face", labels, None, self.d, out=fresh))   # none to carry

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


class CarryOverTests(SyntheticLabels, unittest.TestCase):
    """The labelled files are gone but the gate's detection is shown unchanged on other media: the record carries its
    calibration over to the new code only on a measured, fully identical comparison, and says so."""

    MEASURED = {"pairs": 6, "identical": 6, "media": ["a.mp4", "b.png"], "modes": ["default", "expect_face"]}

    def setUp(self):
        super().setUp()
        self.doc = calibrate.record("face", self.labels(self.face_labels()), None, self.d)
        self.real = calibrate.code_sha256
        self.addCleanup(setattr, calibrate, "code_sha256", self.real)
        calibrate.code_sha256 = lambda gate: "b" * 64   # facegate.py was edited after the record

    def status(self):
        return calibrate.status("face", facegate.THRESHOLDS)

    def test_edited_code_is_uncalibrated_until_carried_over(self):
        self.assertFalse(self.status()["thresholds_calibrated"])
        entry = calibrate.carry_over("face", self.MEASURED, "old vs new on 6 pairs")
        self.assertEqual((entry["from_code_sha256"], entry["to_code_sha256"]), (self.doc["code_sha256"], "b" * 64))
        st = self.status()
        self.assertTrue(st["thresholds_calibrated"])
        self.assertEqual((st["calibrated_on"], st["calibration_basis"]), (self.doc["calibrated_on"], "carried_over"))
        self.assertEqual(json.loads(calibrate.record_path("face").read_text())["code_sha256"], self.doc["code_sha256"])

    def test_a_measurement_must_name_the_code_it_compared(self):
        with self.assertRaises(calibrate.CalibrationRefused):
            calibrate.carry_over("face", {**self.MEASURED, "old_code_sha256": "9" * 64}, "reason")
        with self.assertRaises(calibrate.CalibrationRefused):
            calibrate.carry_over("face", {**self.MEASURED, "new_code_sha256": "9" * 64}, "reason")
        calibrate.carry_over("face", {**self.MEASURED, "old_code_sha256": self.doc["code_sha256"],
                                      "new_code_sha256": "b" * 64}, "reason")
        self.assertTrue(self.status()["thresholds_calibrated"])

    def test_a_direct_calibration_has_no_carry_over_basis(self):
        calibrate.code_sha256 = self.real
        self.assertNotIn("calibration_basis", self.status())

    def test_only_a_fully_identical_measured_comparison_is_accepted(self):
        for bad in ({"pairs": 6, "identical": 5}, {"pairs": 0, "identical": 0}, {"identical": 6}, {}):
            with self.assertRaises(calibrate.CalibrationRefused, msg=bad):
                calibrate.carry_over("face", bad, "reason")
        with self.assertRaises(calibrate.CalibrationRefused):
            calibrate.carry_over("face", self.MEASURED, "  ")
        self.assertFalse(self.status()["thresholds_calibrated"])

    def test_nothing_to_carry_when_the_code_is_the_one_on_record(self):
        calibrate.code_sha256 = self.real
        with self.assertRaises(calibrate.CalibrationRefused):
            calibrate.carry_over("face", self.MEASURED, "reason")

    def test_a_later_edit_breaks_the_chain_and_a_second_carry_extends_it(self):
        calibrate.carry_over("face", self.MEASURED, "first")
        calibrate.code_sha256 = lambda gate: "c" * 64   # edited again
        self.assertFalse(self.status()["thresholds_calibrated"])
        calibrate.carry_over("face", self.MEASURED, "second")
        self.assertTrue(self.status()["thresholds_calibrated"])
        chain = json.loads(calibrate.record_path("face").read_text())["carried_over"]
        self.assertEqual([(c["from_code_sha256"][0], c["to_code_sha256"][0]) for c in chain][1:], [("b", "c")])

    def test_a_tampered_chain_or_other_thresholds_are_not_calibrated(self):
        calibrate.carry_over("face", self.MEASURED, "reason")
        path = calibrate.record_path("face")
        doc = json.loads(path.read_text())
        for edit in (lambda d: d["carried_over"][0].update(from_code_sha256="e" * 64),
                     lambda d: d["carried_over"][0]["measured"].update(identical=5),
                     lambda d: d["carried_over"][0].update(to_code_sha256="d" * 64)):
            bad = json.loads(json.dumps(doc))
            edit(bad)
            path.write_text(json.dumps(bad), encoding="utf-8")
            self.assertFalse(self.status()["thresholds_calibrated"])
        path.write_text(json.dumps(doc), encoding="utf-8")
        self.assertFalse(calibrate.status("face", {**facegate.THRESHOLDS, "step": 99})["thresholds_calibrated"])


class IdentityCalibrateTests(SyntheticLabels, unittest.TestCase):
    """The identity gate calibrates on sets: each item is one shot of one character in one scene configuration,
    judged against the anchor and the set's other members (a fake backend; no weights, no network)."""

    def setUp(self):
        super().setUp()
        from unittest import mock
        from eav import identitygate
        try:
            from tests import test_identitygate as idt
        except ImportError:  # pragma: no cover
            import test_identitygate as idt
        if idt.cv2 is None:
            self.skipTest("OpenCV is not importable")
        self.idt, self.ig = idt, identitygate
        p = mock.patch.object(identitygate, "BACKEND_FACTORY", lambda: idt.FakeBackend())
        p.start()
        self.addCleanup(p.stop)

    def png(self, name, **person):
        path = self.d / name
        self.idt.cv2.imwrite(str(path), self.idt.picture(person))
        return {"path": name, "sha256": calibrate.sha256_file(path)}

    def set_items(self):
        """Set A: shot 11 (large discs, red blouse) is the labelled fail; 7 and 10 pass. Set B: all pass."""
        anchor = {**self.png("anchor.png", r=3), "face_box": list(self.idt.BOX)}
        m7, m10 = {"shot": 7, **self.png("s7.png", r=3)}, {"shot": 10, **self.png("s10.png", r=3)}
        bad = {"shot": 11, **self.png("s11-bad.png", r=14, torso=self.idt.RED)}
        good = {"shot": 11, **self.png("s11-good.png", r=4)}
        items = []
        for name, members, fail in (("A", [m7, m10, bad], 11), ("B", [m7, m10, good], None)):
            for m in members:
                items.append({"id": f"identity/{name}-{m['shot']}", "gate": "identity", "character": "hem_mother",
                              "set": name, "shot": m["shot"], "anchor": anchor, "members": members,
                              "verdict": "fail" if m["shot"] == fail else "pass"})
        return items

    def test_identity_labels_validate_sets(self):
        items = self.set_items()
        self.assertEqual(calibrate.load_labels(self.labels(items))[0], items)
        for drop in ("character", "set", "shot", "anchor", "members"):
            bad = [{k: v for k, v in items[0].items() if k != drop}]
            with self.assertRaises(calibrate.CalibrationRefused, msg=drop):
                calibrate.load_labels(self.labels(bad, f"bad-{drop}.json"))
        for anchor in ({"path": "a.png", "sha256": "x"}, "anchor.png"):
            with self.assertRaises(calibrate.CalibrationRefused):
                calibrate.load_labels(self.labels([{**items[0], "anchor": anchor}], "bad-anchor.json"))
        with self.assertRaises(calibrate.CalibrationRefused):
            calibrate.load_labels(self.labels([{**items[0], "members": [{"shot": 7, "path": "s7.png"}]}], "m.json"))

    def test_identity_review_on_labelled_pass_is_not_fp(self):
        res = calibrate.evaluate("identity", self.set_items(), None, self.d)
        self.assertEqual({k: res[k] for k in ("tp", "fp", "fn")}, {"tp": 1, "fp": 0, "fn": 0})
        self.assertEqual(sorted(res["reviewed"]), ["identity/A-10", "identity/A-7"])   # off only against old 11
        self.assertEqual(res["reviews"], 2)
        self.assertEqual(res["tn"], 3)
        one = [i for i in self.set_items() if i["id"] == "identity/A-7"]
        res = calibrate.evaluate("identity", one, None, self.d)
        self.assertEqual((res["fp"], res["reviews"]), (0, 1))

    def test_identity_record_pins_models_and_code(self):
        from unittest import mock
        doc = calibrate.record("identity", self.labels(self.set_items()), None, self.d)
        self.assertEqual(doc["models"], {k: v["sha256"] for k, v in self.ig.load_models().items()})
        self.assertEqual(sorted(doc["models"]), ["sface", "yunet"])
        self.assertEqual(doc["code_sha256"], calibrate.sha256_file(self.ig.__file__))
        self.assertEqual(doc["result"], {"tp": 1, "fp": 0, "tn": 3, "fn": 0, "reviews": 2})
        self.assertTrue(calibrate.status("identity", self.ig.THRESHOLDS)["thresholds_calibrated"])
        with mock.patch.object(calibrate, "code_sha256", lambda gate: "0" * 64):
            self.assertFalse(calibrate.status("identity", self.ig.THRESHOLDS)["thresholds_calibrated"])
        other = self.d / "models-identity.txt"
        other.write_text(self.ig.MODELS_FILE.read_text().replace("ebafce4e", "ebafce4f"))
        with mock.patch.object(self.ig, "MODELS_FILE", other):
            self.assertFalse(calibrate.status("identity", self.ig.THRESHOLDS)["thresholds_calibrated"])
        self.assertTrue(calibrate.status("identity", self.ig.THRESHOLDS)["thresholds_calibrated"])

    def test_identity_grid_never_accepts_a_miss(self):
        items = self.set_items()
        with self.assertRaises(calibrate.CalibrationRefused) as cm:
            calibrate.propose("identity", items, self.d, grid={"ear_ratio_fail": [99.0], "torso_red_fail": [9.0]})
        self.assertIn("identity/A-11", str(cm.exception))
        p = calibrate.propose("identity", items, self.d)
        self.assertEqual(p["result"]["fn"], 0)
        self.assertEqual(p["tried"], 9)
        with self.assertRaises(calibrate.CalibrationRefused):
            calibrate.record("identity", self.labels(items), {"ear_ratio_fail": 99.0, "torso_red_fail": 9.0}, self.d)
        self.assertFalse(calibrate.record_path("identity").exists())

    def test_identity_without_weights_is_unavailable(self):
        def missing():
            raise self.ig.ModelsMissing("yunet is missing: run fetch-models")
        from unittest import mock
        with mock.patch.object(self.ig, "BACKEND_FACTORY", missing):
            res = calibrate.evaluate("identity", self.set_items(), None, self.d)
        self.assertEqual(len(res["unavailable"]), 6)
        self.assertIn("fetch-models", res["items"][0]["unavailable"])


@unittest.skipUnless((REPO / "production" / "audiovisual" / "bicharak").is_dir(),
                     "scene 14 evidence is local production media")
class SceneFourteenCalibrationTests(unittest.TestCase):
    """The committed labels: every known-bad item is caught, and the committed records hold for the gates' current
    thresholds (so a gate run says calibrated_on, on this evidence only)."""

    def test_both_gates_miss_nothing_on_the_scene_14_labels(self):
        items, sha = calibrate.load_labels(LABELS)
        for gate in ("face", "motion"):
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

    def test_identity_gate_catches_shot_11_on_the_scene_14_sets(self):
        """Needs the pinned YuNet and SFace weights (eav fetch-models); skipped, never faked, without them."""
        from eav import identitygate
        try:
            identitygate.BACKEND_FACTORY()
        except identitygate.ModelsMissing as e:
            self.skipTest(f"identity weights absent ({e})")
        items, sha = calibrate.load_labels(LABELS)
        res = calibrate.evaluate("identity", items, None, REPO)
        if res["unavailable"]:
            self.skipTest(f"local media missing: {res['unavailable']}")
        self.assertEqual((res["tp"], res["fn"], res["fp"]), (1, 0, 0))
        rec = json.loads(calibrate.record_path("identity").read_text())
        self.assertEqual((rec["calibrated_on"], rec["code_sha256"]), (sha, calibrate.code_sha256("identity")))
        self.assertTrue(calibrate.status("identity", identitygate.THRESHOLDS)["thresholds_calibrated"])


if __name__ == "__main__":
    unittest.main()
