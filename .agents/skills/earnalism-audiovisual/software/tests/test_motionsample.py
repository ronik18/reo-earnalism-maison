import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from eav import motionsample, stillreview


class TimesTests(unittest.TestCase):
    def test_times_include_ends_middle_and_peaks(self):
        t = motionsample.times(4.0, peaks=(1.0, 3.0))
        self.assertEqual(t, sorted([0.0, 2.0, 4.0 - 1 / 24, 1.0, 3.0]))

    def test_times_clamp_and_dedupe(self):
        t = motionsample.times(2.0, peaks=(-5, 9, 1.0, 1.0 + 0.01, 0.01))
        top = 2.0 - 1 / 24
        self.assertEqual(t[0], 0.0)
        self.assertAlmostEqual(t[-1], top)
        self.assertTrue(all(0 <= x <= top for x in t))
        self.assertEqual(len(t), 3)   # 0, 1.0 (middle, peaks merge), last
        self.assertTrue(all(b - a >= 1 / 24 - 1e-9 for a, b in zip(t, t[1:])))


@unittest.skipUnless(shutil.which("ffmpeg"), "no ffmpeg")
class ExtractTests(unittest.TestCase):
    def test_extract_makes_pngs(self):
        d = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, d, True)
        v = d / "v.mp4"
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "testsrc=s=160x90:r=24:d=2", "-pix_fmt",
                        "yuv420p", str(v)], check=True)
        out = motionsample.extract(v, motionsample.times(2.0), d / "o")
        self.assertEqual(len(out), 3)
        for e in out:
            f = Path(e["file"])
            self.assertTrue(f.is_file() and f.read_bytes()[:4] == b"\x89PNG")
            self.assertEqual(len(e["sha256"]), 64)


class RowsTests(unittest.TestCase):
    def test_rows_bind_camera_sha(self):
        cam = {"move": "push", "amount": 0.1}
        samples = [{"t": 0.0, "file": "a.png", "sha256": "a" * 64}, {"t": 1.0, "file": "b.png", "sha256": "b" * 64}]
        rows = motionsample.review_rows(samples, "s1-3", cam)
        self.assertEqual(len(rows), 2)
        for r in rows:
            self.assertEqual(r["camera_sha256"], stillreview.camera_sha(cam))
            self.assertEqual(r["key"], "s1-3")
        self.assertEqual([r["sha256"] for r in rows], ["a" * 64, "b" * 64])

    def test_rows_with_a_source_are_one_row_with_views(self):
        cam = {"move": "push"}
        src = {"kind": "clip", "path": "clips/s1-3.mp4", "sha256": "c" * 64}
        samples = [{"t": 0.0, "file": "a.png", "sha256": "a" * 64}, {"t": 1.0, "file": "b.png", "sha256": "b" * 64}]
        rows = motionsample.review_rows(samples, "s1-3", cam, src)
        self.assertEqual(len(rows), 1)
        r = rows[0]
        self.assertEqual((r["kind"], r["path"], r["sha256"]), ("clip", "clips/s1-3.mp4", "c" * 64))
        self.assertEqual([v["file"] for v in r["views"]], ["a.png", "b.png"])
        with self.assertRaises(ValueError):
            motionsample.review_rows([], "k", cam, {"kind": "frame", "path": "p", "sha256": "d" * 64})

    def test_a_defect_on_one_sample_survives_a_clean_verdict_on_another(self):
        cam = {"move": "push"}
        src = {"kind": "still", "path": "s.png", "sha256": "c" * 64}
        row = motionsample.review_rows([{"t": 0.0, "file": "a.png", "sha256": "a" * 64}], "s1-3", cam, src)[0]
        review = {"records": {}}
        defect = {"kind": "hands", "severity": "high", "detail": "six fingers at t=1.0"}
        motionsample.record(review, row, "defect", [defect], "r1")
        rec = motionsample.record(review, row, "clean", [], "r1")   # the last sample is clean
        self.assertEqual(rec["verdict"], "defect")
        self.assertEqual(len(rec["defects"]), 1)
        self.assertNotIn("camera_sha256", rec["defects"][0])   # hands is a pixel defect, not camera-bound
        self.assertEqual(review["records"]["c" * 64]["verdict"], "defect")
        self.assertEqual(motionsample.record({"records": {}}, row, "clean", [], "r1")["verdict"], "clean")

    def row(self, cam):
        src = {"kind": "still", "path": "s.png", "sha256": "c" * 64}
        return motionsample.review_rows([{"t": 0.0, "file": "a.png", "sha256": "a" * 64}], "s1-3", cam, src)[0]

    def test_pixel_defect_survives_a_camera_change_and_motion_defect_clears(self):
        cam, flat = {"move": "push"}, {"move": "flat"}
        row, review = self.row(cam), {"records": {}}
        motionsample.record(review, row, "defect", [{"kind": "hands", "severity": "high", "detail": "six fingers"}], "r")
        motionsample.record(review, row, "defect", [{"kind": "motion", "severity": "high", "detail": "tear"}], "r")
        media = [{"key": "s1-3", "kind": "still", "path": "s.png", "sha256": "c" * 64}]
        ev = stillreview.evaluate(review, media, {"s1-3": stillreview.camera_sha(flat)})
        self.assertEqual([d["kind"] for d in ev["defects"]], ["hands"])
        self.assertEqual([d["kind"] for d in ev["cleared"]], ["motion"])
        same = stillreview.evaluate(review, media, {"s1-3": stillreview.camera_sha(cam)})
        self.assertEqual(len(same["defects"]), 2)

    def test_verdict_is_validated_like_put(self):
        row, review = self.row({"m": 1}), {"records": {}}
        with self.assertRaises(ValueError):
            motionsample.record(review, row, "defect", [], "r")
        with self.assertRaises(ValueError):
            motionsample.record(review, row, "clean", [{"kind": "hands", "severity": "low", "detail": "x"}], "r")
        with self.assertRaises(ValueError):
            motionsample.record(review, row, "maybe", [], "r")


if __name__ == "__main__":
    unittest.main()
