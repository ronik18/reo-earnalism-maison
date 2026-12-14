"""Face and eye anomaly gate (owner request 28 Nov 2026): synthetic cartoon faces, clip persistence, the sheet,
the CLI command, qc's faces gate and the scene 14 evidence (when the local media is present)."""
import json
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import numpy as np
from PIL import Image, ImageDraw

from eav import calibrate, cli, facegate
from eav.record import Record

SKIN, OUTLINE, WHITE, PUPIL, WALL = (176, 112, 70), (40, 22, 14), (246, 242, 234), (16, 10, 8), (236, 220, 178)
REPO = next(p for p in Path(__file__).resolve().parents if (p / "AGENTS.md").is_file())
EVIDENCE = REPO / "production" / "audiovisual" / "bicharak"
TAKE_9P = EVIDENCE / "film_clips" / "motion-pilot6-f01s014" / "clips" / "f01s014-9p.mp4"
STILL_9 = EVIDENCE / "pilot" / "v6" / "art" / "f01s014-9.png"
STILL_9_FIXED = EVIDENCE / "pilot" / "v6" / "art" / "f01s014-9-onepupil.png"   # touch-up r2, fb63974
TAKE_14X = EVIDENCE / "pilot" / "v5" / "root" / "film_clips" / "clips-f01s014-fix-r1" / "clips" / "f01s014-14x.mp4"
SHA_9P = "2a13b6d59363b4fe19a6212d8132d07b5af1efec2fba8386afb78c6ee106ea63"


def face(w=640, h=360, left="one", right="one", glow=False, dx=0, eye_w=56, eye_h=40, cx=320, cy=170):
    """A flat cartoon face: a skin disc, two outlined eye whites, pupils per eye ("one", "two", "none")."""
    im = Image.new("RGB", (w, h), WALL)
    d = ImageDraw.Draw(im)
    d.ellipse([cx - 150, cy - 140, cx + 150, cy + 170], fill=SKIN)
    for ex, kind in ((cx - 70, left), (cx + 70, right)):
        box = [ex - eye_w // 2, cy - eye_h // 2, ex + eye_w // 2, cy + eye_h // 2]
        d.ellipse(box, fill=WHITE, outline=OUTLINE, width=3)
        px = ex + dx
        if kind == "one":
            d.ellipse([px - 9, cy - 9, px + 9, cy + 9], fill=PUPIL)
            d.ellipse([px - 4, cy - 6, px - 1, cy - 3], fill=WHITE)            # a specular highlight
        elif kind == "two":
            for off in (-13, 13):
                d.ellipse([px + off - 8, cy - 8, px + off + 8, cy + 8], fill=PUPIL)
                d.ellipse([px + off - 3, cy - 5, px + off, cy - 2], fill=WHITE)
    d.arc([cx - 40, cy + 70, cx + 40, cy + 110], 20, 160, fill=OUTLINE, width=3)
    if glow:
        d.rectangle([20, 25, 90, 70], fill=(50, 44, 40))                       # dark slats ...
        d.rectangle([40, 40, 60, 50], fill=(150, 250, 235))                   # ... and a pale cyan LED-like light
    return im


def write_clip(path: Path, frames):
    w, h = frames[0].size
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{w}x{h}",
                          "-r", "24", "-i", "-", "-c:v", "libx264", "-crf", "12", "-pix_fmt", "yuv420p", str(path)],
                         stdin=subprocess.PIPE)
    p.communicate(b"".join(np.asarray(f, np.uint8).tobytes() for f in frames))
    assert p.returncode == 0
    return path


class FaceGateStillTests(unittest.TestCase):
    def setUp(self):
        self._t = tempfile.TemporaryDirectory()
        self.d = Path(self._t.name)

    def tearDown(self):
        self._t.cleanup()

    def still(self, name, im):
        p = self.d / name
        im.save(p)
        return p

    def test_normal_face_passes_with_two_eyes_one_pupil_each(self):
        r = facegate.check(self.still("ok.png", face()))
        self.assertTrue(r["pass"], r["notes"])
        self.assertFalse(r["needs_review"], r["notes"])
        eyes = [e for e in r["frames"][0]["eyes"] if e["skin"] >= facegate.THRESHOLDS["skin_min"]]
        self.assertEqual(sorted(len(e["pupils"]) for e in eyes), [1, 1])
        self.assertEqual(len(r["frames"][0]["pairs"]), 1)

    def test_double_pupil_fails_a_still(self):
        r = facegate.check(self.still("two.png", face(right="two")))
        self.assertFalse(r["pass"])
        self.assertEqual([(f["kind"], f["severity"]) for f in r["findings"]], [("double_pupil", "fail")])
        self.assertIn("two pupils in one eye", r["notes"][0])

    def test_missing_pupil_in_an_open_eye_fails_a_still(self):
        r = facegate.check(self.still("none.png", face(left="none")))
        self.assertFalse(r["pass"])
        self.assertEqual([(f["kind"], f["severity"]) for f in r["findings"]], [("missing_pupil", "fail")])

    def test_double_pupil_fails_under_fair_skin_night_and_moonlight(self):
        """I1: the gate must not go blind outside the warm daylight palette."""
        global SKIN
        saved = SKIN
        try:
            for skin in ((236, 200, 178), (250, 215, 190), (176, 112, 70), (120, 75, 45)):
                SKIN = skin
                for name, gain in (("day", (1, 1, 1)), ("night", (0.45, 0.45, 0.45)),
                                   ("moon", (0.36, 0.44, 0.68))):
                    lit = lambda im: Image.fromarray(np.clip(np.asarray(im, np.float32) * gain, 0, 255).astype(np.uint8))
                    bad = facegate.check(self.still("bad.png", lit(face(right="two"))))
                    self.assertEqual([(f["kind"], f["severity"]) for f in bad["findings"]], [("double_pupil", "fail")],
                                     (skin, name))
                    ok = facegate.check(self.still("ok.png", lit(face())))
                    self.assertTrue(ok["pass"] and not ok["needs_review"] and ok["face_frames"] == 1, (skin, name))
        finally:
            SKIN = saved

    def test_an_extreme_close_up_eye_is_judged_on_its_own(self):
        """I1: one eye filling the frame (scene 14 shot 5) is judged, not dropped as too big."""
        def eye(kind):
            im = Image.new("RGB", (640, 360), SKIN)
            d = ImageDraw.Draw(im)
            d.ellipse([170, 90, 470, 270], fill=WHITE, outline=OUTLINE, width=6)
            if kind == "one":
                d.ellipse([280, 140, 360, 220], fill=PUPIL)
                d.ellipse([300, 155, 315, 170], fill=WHITE)
            elif kind == "two":
                for cx in (250, 390):
                    d.ellipse([cx - 32, 148, cx + 32, 212], fill=PUPIL)
                    d.ellipse([cx - 14, 158, cx - 4, 168], fill=WHITE)
            return im
        ok = facegate.check(self.still("eye.png", eye("one")), key="eye")
        self.assertEqual(ok["face_frames"], 1, ok["notes"])
        self.assertTrue(ok["pass"] and not ok["needs_review"], ok["notes"])
        self.assertIn("double_pupil", [f["kind"] for f in facegate.check(self.still("e2.png", eye("two")))["findings"]])
        self.assertEqual([f["kind"] for f in facegate.check(self.still("e0.png", eye("none")))["findings"]],
                         ["missing_pupil"])

    def test_no_face_with_a_character_expected_is_not_judged_review(self):
        wall = self.still("wall.png", Image.new("RGB", (320, 180), WALL))
        r = facegate.check(wall, expect_face=True)
        self.assertTrue(r["pass"])
        self.assertTrue(r["needs_review"])
        self.assertTrue(r["not_judged"])
        self.assertEqual([f["kind"] for f in r["findings"]], ["not_judged"])
        self.assertFalse(facegate.check(wall)["needs_review"])           # nothing expected: noted, not a finding

    def test_expect_no_face_fails_a_still_with_a_face(self):
        r = facegate.gate(self.still("face.png", face()), self.d / "o", expect_no_face=True)
        self.assertFalse(r["pass"])
        self.assertGreaterEqual(r["faces_found"], 1)
        self.assertTrue(r["expect_no_face"])
        self.assertIn("a face was found where none is allowed", " ".join(r["notes"]))
        self.assertFalse(r["needs_review"])

    def test_expect_no_face_passes_a_map_like_image(self):
        im = Image.new("RGB", (640, 360), WALL)
        d = ImageDraw.Draw(im)
        for i in range(0, 640, 40):
            d.line([i, 0, 640 - i, 360], fill=OUTLINE, width=2)
        d.rectangle([100, 80, 300, 220], outline=OUTLINE, width=3)
        r = facegate.gate(self.still("map.png", im), self.d / "o", expect_no_face=True)
        self.assertTrue(r["pass"], r["notes"])
        self.assertEqual(r["faces_found"], 0)
        self.assertTrue(r["expect_no_face"])
        self.assertNotIn("NOT JUDGED", " ".join(r["notes"]))     # no face judged is what this mode wants

    def test_back_of_head_silhouette_passes(self):
        im = Image.new("RGB", (640, 360), (238, 232, 220))
        ImageDraw.Draw(im).ellipse([240, 40, 400, 220], fill=(30, 24, 22))
        r = facegate.gate(self.still("head.png", im), self.d / "o", expect_no_face=True)
        self.assertTrue(r["pass"], r["notes"])
        self.assertEqual(r["faces_found"], 0)

    def test_unreadable_file_is_not_faceless(self):
        bad = self.d / "empty.png"
        bad.write_bytes(b"")
        r = facegate.gate(bad, self.d / "o", expect_no_face=True)
        self.assertFalse(r["pass"])
        self.assertIn("could not be judged", " ".join(r["notes"]))
        self.assertTrue(r["expect_no_face"])
        self.assertFalse((self.d / "o" / "empty.faces.png").exists())

    def _truncated(self, name="cut.png"):
        """A real image with its tail cut off: non-empty, opens, cannot be decoded to the end."""
        whole = self.still("whole.png", face())
        bad = self.d / name
        bad.write_bytes(whole.read_bytes()[:len(whole.read_bytes()) // 2])
        self.assertGreater(bad.stat().st_size, 0)
        return bad

    def test_a_truncated_nonempty_image_is_not_faceless(self):
        bad = self._truncated()
        r = facegate.gate(bad, self.d / "o", expect_no_face=True)
        self.assertFalse(r["pass"])
        self.assertTrue(r["unreadable"])
        self.assertEqual(r["sampled"], 0)
        self.assertIn("could not be judged", " ".join(r["notes"]))
        self.assertTrue(r["expect_no_face"])
        self.assertFalse((self.d / "o" / "cut.faces.png").exists())
        saved = json.loads((self.d / "o" / "cut.face.json").read_text(encoding="utf-8"))
        self.assertTrue(saved["unreadable"] and saved["pass"] is False)

    def test_an_unreadable_image_without_the_flag_raises_unavailable(self):
        """With expect_no_face off the gate has no faceless verdict to fail: it cannot run, and says so (never a pass)."""
        for bad in (self._truncated(), self.d / "empty.png"):
            if not bad.exists():
                bad.write_bytes(b"")
            with self.assertRaises(facegate.Unavailable):
                facegate.check(bad)
            with self.assertRaises(facegate.Unavailable):
                facegate.gate(bad, self.d / "o")
            self.assertFalse((self.d / "o" / f"{bad.stem}.face.json").exists())

    def test_both_expectations_raise(self):
        p = self.still("face.png", face())
        for fn in (facegate.check, facegate.gate):
            with self.assertRaises(ValueError):
                fn(p, expect_face=True, expect_no_face=True)
        with self.assertRaises(ValueError):
            facegate.judge([], "still", expect_face=True, expect_no_face=True)

    def test_cache_not_reused_across_expect_no_face(self):
        p = self.still("face.png", face())
        out = self.d / "o"
        first = facegate.gate(p, out)
        self.assertTrue(first["pass"])
        self.assertFalse(first["expect_no_face"])
        second = facegate.gate(p, out, expect_no_face=True)          # same sha256: must be re-judged, not reused
        self.assertFalse(second["pass"])
        self.assertTrue(second["expect_no_face"])
        third = facegate.gate(p, out)
        self.assertTrue(third["pass"])
        self.assertFalse(third["expect_no_face"])

    def test_pupil_pressed_into_the_corner_is_not_missing(self):
        r = facegate.check(self.still("side.png", face(dx=-20)))       # both pupils look hard left
        self.assertNotIn("missing_pupil", [f["kind"] for f in r["findings"]], r["notes"])

    def test_a_bed_or_pillow_is_not_judged_a_face_after_brightening(self):
        """Minor (facegate re-review): the light-normalised re-judge counted scene 14 still 3 (an empty bed) as a
        judged face. Re-judged, a frame counts only with a measured pupil in an eye-like white."""
        im = Image.new("RGB", (640, 360), (30, 20, 12))
        d = ImageDraw.Draw(im)
        d.rectangle([150, 120, 520, 330], fill=(60, 38, 22))                   # a warm bed in the dark
        d.rounded_rectangle([262, 142, 298, 218], 8, fill=(8, 5, 4))           # a pillow's dark edge ...
        d.rounded_rectangle([270, 150, 290, 210], 6, fill=(85, 83, 79))        # ... a tall pale pillow ...
        d.rectangle([276, 196, 284, 206], fill=(8, 5, 4))                      # ... and a dark fold in it
        stretched = facegate._analyse(facegate.normalise_light(np.asarray(im)), facegate.THRESHOLDS, glows=False)
        self.assertTrue(facegate._judged(stretched, facegate.THRESHOLDS))      # what the old re-judge accepted
        r = facegate.check(self.still("bed.png", im), expect_face=True)
        self.assertEqual(r["face_frames"], 0, r["frames"][0]["eyes"])
        self.assertEqual([f["kind"] for f in r["findings"]], ["not_judged"])
        night = Image.fromarray((np.asarray(face(), np.float32) * 0.45).astype(np.uint8))
        self.assertEqual(facegate.check(self.still("night.png", night))["face_frames"], 1)   # a real face still is

    def test_a_tall_pot_handle_is_not_an_eye_off_the_face(self):
        """Minor (take 9r frames 78-120): the brass pot's handle, a tall white loop with a dark core, read as an
        eye off the face. An eye is wider than tall (eye_max_open); the handle measured 1.71."""
        im = face()
        d = ImageDraw.Draw(im)
        d.rectangle([520, 200, 640, 360], fill=(70, 60, 50))                  # dark wood, no skin
        d.ellipse([560, 230, 592, 300], fill=WHITE, outline=OUTLINE, width=3)  # 32 x 70: taller than wide
        d.ellipse([567, 256, 585, 274], fill=PUPIL)
        fr = facegate.analyse_image(np.asarray(im))
        handle = [e for e in fr["eyes"] if e["box"][0] > 540]
        self.assertTrue(handle and handle[0]["pupils"] and handle[0]["open"] > facegate.THRESHOLDS["eye_max_open"],
                        handle)
        self.assertNotIn("eye_off_face", [f["kind"] for f in fr["findings"]])
        d.rectangle([520, 200, 640, 360], fill=(70, 60, 50))
        d.ellipse([548, 250, 604, 282], fill=WHITE, outline=OUTLINE, width=3)  # an eye-shaped white there still is
        d.ellipse([567, 257, 585, 275], fill=PUPIL)
        self.assertIn("eye_off_face", [f["kind"] for f in facegate.analyse_image(np.asarray(im))["findings"]])

    def test_a_lone_white_far_larger_than_the_pair_is_not_a_close_up_eye(self):
        """Take 14y frame 68: a 17771 px leaf in her hands beside eyes of 420 px read as a close-up eye with no
        pupil. A frame with a convincing pair is not an extreme close-up."""
        im = face(w=1280, h=720, cx=400, cy=200)
        d = ImageDraw.Draw(im)
        d.rectangle([700, 380, 1180, 700], fill=SKIN)
        d.ellipse([800, 450, 1080, 640], fill=WHITE, outline=OUTLINE, width=6)  # big, outlined, no pupil
        r = facegate.check(self.still("leaf.png", im))
        self.assertNotIn("missing_pupil", [f["kind"] for f in r["findings"]], r["notes"])
        alone = Image.new("RGB", (1280, 720), SKIN)
        ImageDraw.Draw(alone).ellipse([500, 260, 780, 450], fill=WHITE, outline=OUTLINE, width=6)
        self.assertEqual([f["kind"] for f in facegate.check(self.still("eye.png", alone))["findings"]],
                         ["missing_pupil"])                                     # with no pair it is still judged

    def test_thresholds_comments_are_not_mangled(self):
        """Minor: a comment was spliced onto judged_min_frac's line; one comment per threshold line."""
        src = Path(facegate.__file__).read_text(encoding="utf-8")
        block = src[src.index("THRESHOLDS = {"):src.index("}", src.index("THRESHOLDS = {"))]
        for line in block.splitlines():
            self.assertLessEqual(line.count("#"), 1, line)
        self.assertRegex(block, r'"open_min_ratio": 0\.35, +# an eye is open')

    def test_cyan_glow_is_listed_for_review(self):
        r = facegate.check(self.still("glow.png", face(glow=True)))
        self.assertTrue(r["pass"])
        self.assertTrue(r["needs_review"])
        self.assertEqual([f["kind"] for f in r["findings"]], ["glow"])

    def test_no_face_is_not_judged(self):
        r = facegate.check(self.still("wall.png", Image.new("RGB", (320, 180), WALL)))
        self.assertTrue(r["pass"])
        self.assertEqual(r["face_frames"], 0)
        self.assertTrue(r["not_judged"])
        self.assertIn("NOT JUDGED", " ".join(r["notes"]))

    def test_gate_writes_json_and_sheet_and_never_touches_the_source(self):
        src = self.still("two.png", face(right="two"))
        before = src.read_bytes()
        out = self.d / "out"
        r = facegate.gate(src, out)
        self.assertEqual(src.read_bytes(), before)
        doc = json.loads((out / "two.face.json").read_text())
        cal = calibrate.status("face", facegate.THRESHOLDS)      # calibrated only on the labelled scene 14 record
        self.assertEqual((doc["thresholds_calibrated"], doc["calibrated_on"]),
                         (cal["thresholds_calibrated"], cal["calibrated_on"]))
        self.assertEqual(doc["thresholds"]["double_persist"], facegate.THRESHOLDS["double_persist"])
        self.assertEqual(doc["sha256"], facegate.sha256_file(src))
        self.assertIn("not measured", doc["identity"])
        self.assertEqual(r["sheet"], "two.faces.png")
        sheet = Image.open(out / "two.faces.png").convert("RGB")
        a = np.asarray(sheet)
        self.assertTrue(((a[..., 0] > 200) & (a[..., 1] < 40) & (a[..., 2] < 40)).any(), "flagged tile boxed in red")
        again = facegate.gate(src, out)                                   # reused: same sha256 and thresholds
        self.assertEqual(again["frames"], r["frames"])

    def test_fails_closed_without_opencv(self):
        saved = facegate.cv2
        facegate.cv2 = None
        try:
            self.assertFalse(facegate.available())
            with self.assertRaises(facegate.Unavailable):
                facegate.check(self.still("ok.png", face()))
        finally:
            facegate.cv2 = saved


class FaceGateClipTests(unittest.TestCase):
    def setUp(self):
        self._t = tempfile.TemporaryDirectory()
        self.d = Path(self._t.name)

    def tearDown(self):
        self._t.cleanup()

    def test_persistent_double_pupil_fails_and_its_frames_are_listed(self):
        frames = [face() for _ in range(8)] + [face(right="two") for _ in range(12)] + [face() for _ in range(4)]
        r = facegate.check(write_clip(self.d / "c.mp4", frames))
        self.assertFalse(r["pass"])
        dbl = [f for f in r["findings"] if f["kind"] == "double_pupil"]
        self.assertEqual(len(dbl), 1)
        self.assertEqual(dbl[0]["severity"], "fail")
        self.assertTrue(set(dbl[0]["frames"]) <= set(range(8, 20)), dbl[0]["frames"])
        self.assertGreaterEqual(len(dbl[0]["frames"]), facegate.THRESHOLDS["double_persist"])
        self.assertEqual(dbl[0]["times"][0], round(dbl[0]["frames"][0] / 24, 3))

    def test_a_one_sample_double_is_only_review(self):
        frames = [face() for _ in range(10)] + [face(right="two")] + [face() for _ in range(9)]
        r = facegate.check(write_clip(self.d / "c.mp4", frames), {"step": 1})
        self.assertTrue(r["pass"], r["notes"])
        self.assertTrue(r["needs_review"])
        self.assertEqual([(f["kind"], f["severity"], f["frames"]) for f in r["findings"]],
                         [("double_pupil", "review", [10])])

    def test_clean_clip_passes_and_gets_a_sheet(self):
        frames = [face(dx=(i % 6) - 3) for i in range(16)]
        clip = write_clip(self.d / "ok.mp4", frames)
        r = facegate.gate(clip, self.d / "out")
        self.assertTrue(r["pass"], r["notes"])
        self.assertFalse(r["needs_review"], r["notes"])
        self.assertEqual(r["sampled"], 8)                                  # every 2nd frame
        self.assertTrue((self.d / "out" / "ok.faces.png").is_file())

    def test_persistent_missing_pupil_fails_a_clip(self):
        frames = [face() for _ in range(4)] + [face(left="none") for _ in range(12)]
        r = facegate.check(write_clip(self.d / "m.mp4", frames))
        self.assertFalse(r["pass"])
        miss = [f for f in r["findings"] if f["kind"] == "missing_pupil"]
        self.assertEqual([f["severity"] for f in miss], ["fail"])
        self.assertGreaterEqual(len(miss[0]["frames"]), facegate.THRESHOLDS["missing_persist"])

    def test_a_clip_without_a_face_where_one_is_expected_is_not_judged(self):
        frames = [Image.new("RGB", (320, 180), WALL) for _ in range(8)]
        r = facegate.check(write_clip(self.d / "w.mp4", frames), expect_face=True)
        self.assertTrue(r["needs_review"])
        nj = [f for f in r["findings"] if f["kind"] == "not_judged"]
        self.assertEqual(nj[0]["frames"], [0, 2, 4, 6])

    def test_sudden_eye_change_is_review(self):
        frames = [face(w=960, h=540) for _ in range(6)] + [face(w=960, h=540, eye_w=100, eye_h=70) for _ in range(6)]
        r = facegate.check(write_clip(self.d / "m.mp4", frames), {"step": 1})
        self.assertIn("morph", [f["kind"] for f in r["findings"]], r["notes"])
        self.assertTrue(r["pass"])


class FaceGateCliTests(unittest.TestCase):
    def setUp(self):
        self._t = tempfile.TemporaryDirectory()
        self.d = Path(self._t.name)

    def tearDown(self):
        self._t.cleanup()

    def run_cli(self, *argv):
        import contextlib
        import io
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            code = cli.main([str(a) for a in argv])
        return code, buf.getvalue()

    def test_facegate_command_on_a_folder(self):
        folder = self.d / "media"
        folder.mkdir()
        face().save(folder / "ok.png")
        face(left="two").save(folder / "bad.png")
        code, out = self.run_cli("facegate", folder, "--out", self.d / "out")
        self.assertEqual(code, 5, out)
        self.assertIn("FAIL   bad.png", out)
        self.assertIn("pass   ok.png", out)
        self.assertTrue((self.d / "out" / "bad.face.json").is_file())
        code, out = self.run_cli("facegate", folder / "ok.png", "--out", self.d / "out")
        self.assertEqual(code, 0, out)

    def test_facegate_command_expect_face_and_fails_closed(self):
        wall = self.d / "wall.png"
        Image.new("RGB", (320, 180), WALL).save(wall)
        code, out = self.run_cli("facegate", wall, "--out", self.d / "o1", "--expect-face")
        self.assertEqual(code, 0, out)
        self.assertIn("REVIEW wall.png", out)
        self.assertIn("not judged", out)
        saved = facegate.cv2
        facegate.cv2 = None
        try:
            code, out = self.run_cli("facegate", wall, "--out", self.d / "o2")
        finally:
            facegate.cv2 = saved
        self.assertEqual(code, 2, out)
        self.assertIn("cannot run", out)

    def test_facegate_command_expect_no_face(self):
        face().save(self.d / "face.png")
        Image.new("RGB", (320, 180), WALL).save(self.d / "wall.png")
        code, out = self.run_cli("facegate", self.d / "face.png", "--out", self.d / "o1", "--expect-no-face")
        self.assertEqual(code, 5, out)
        self.assertIn("FAIL   face.png", out)
        self.assertIn("faces_found=1", out)
        code, out = self.run_cli("facegate", self.d / "wall.png", "--out", self.d / "o2", "--expect-no-face")
        self.assertEqual(code, 0, out)
        self.assertIn("faces_found=0", out)
        code, out = self.run_cli("facegate", self.d / "wall.png", "--out", self.d / "o3", "--expect-face",
                                 "--expect-no-face")
        self.assertEqual(code, 2, out)

    def test_facegate_command_notes_a_verdict_name_the_release_pack_will_not_read(self):
        """Verdicts are named after the file's stem; into qc/faces/<scene> they must be <scene>-<n>, else a clear note."""
        scene = self.d / "qc" / "faces" / "s1"
        Image.new("RGB", (320, 180), WALL).save(self.d / "s1-1.png")
        Image.new("RGB", (320, 180), WALL).save(self.d / "s1-2--c2.png")
        Image.new("RGB", (320, 180), WALL).save(self.d / "other.png")
        code, out = self.run_cli("facegate", self.d / "s1-1.png", "--out", scene, "--expect-no-face")
        self.assertEqual(code, 0, out)
        self.assertNotIn("NOTE", out)
        code, out = self.run_cli("facegate", self.d / "s1-2--c2.png", self.d / "other.png", "--out", scene,
                                 "--expect-no-face")
        self.assertEqual(code, 0, out)                                   # a note, not a failure: the pack is the hold
        self.assertIn("NOTE s1-2--c2.png: its verdict is named s1-2--c2.face.json", out)
        self.assertIn("NOTE other.png: its verdict is named other.face.json", out)
        self.assertIn("s1-<n>.face.json", out)
        code, out = self.run_cli("facegate", self.d / "other.png", "--out", self.d / "elsewhere", "--expect-no-face")
        self.assertNotIn("NOTE", out)                                    # not a qc/faces/<scene> folder: nothing to check
        code, out = self.run_cli("facegate", self.d / "other.png", "--out", scene)
        self.assertNotIn("NOTE", out)                                    # only for the faceless verdicts the pack reads

    def test_facegate_command_unreadable_prints_no_face_count(self):
        """An unreadable image fails, and the line says nothing was judged: it never reports faces_found=0."""
        bad = self.d / "empty.png"
        bad.write_bytes(b"")
        code, out = self.run_cli("facegate", bad, "--out", self.d / "o1", "--expect-no-face")
        self.assertEqual(code, 5, out)
        self.assertIn("FAIL   empty.png", out)
        self.assertIn("faces_found=n/a (unreadable", out)
        self.assertNotIn("faces_found=0", out)

    def test_facegate_command_unreadable_without_the_flag_is_not_run(self):
        bad = self.d / "empty.png"
        bad.write_bytes(b"")
        code, out = self.run_cli("facegate", bad, "--out", self.d / "o1")
        self.assertEqual(code, 5, out)
        self.assertIn("NOT RUN empty.png", out)
        self.assertNotIn("faces_found", out)


def _shots_film(test, still_im, override=None, shot_extra=None, face_media=None, legacy=False):
    """A minimal shots film with one glide shot whose picked still is `still_im`, ready for qc. Its face media are
    recorded as film --shots records them, unless `face_media` is given or `legacy` (a cut from before the record)."""
    test.init_and_plan()
    fd = test.root / "film" / "film-01"
    for sub in ("shots", "stills", "voice", "audio"):
        (fd / sub).mkdir(parents=True, exist_ok=True)
    still_im.save(fd / "stills" / "s1-1.png")
    video = fd / "film-01.mp4"
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "testsrc2=s=160x90:d=4:r=24",
                    "-f", "lavfi", "-i", "sine=f=220:d=4:r=48000", "-shortest", "-pix_fmt", "yuv420p",
                    str(video)], check=True)
    (fd / "shots" / "s1.json").write_text(json.dumps({"scene_id": "s1", "seconds": 4.0, "shots": [
        {"n": 1, "motion": "glide", "start": 0.0, "end": 4.0, "sound": {"sfx": []}, **(shot_extra or {})}]}))
    if override:
        (test.root / "picks").mkdir(exist_ok=True)
        (test.root / "picks" / "gate-overrides.json").write_text(json.dumps(override))
    if face_media is None and not legacy:
        face_media = [{"scene": "s1", "shot": 1, "kind": "still", "key": "s1-1", "path": "film/film-01/stills/s1-1.png",
                       "sha256": facegate.sha256_file(fd / "stills" / "s1-1.png"),
                       "expect_face": cli._expects_face(shot_extra or {})}]
    Record.load(test.root).add_artifact("film", video, {"target": "film-01", "mode": "shots", "scenes": ["s1"],
                                                        **({"face_media": face_media} if face_media is not None else {})})


try:
    from tests.test_cli import RATES, SOURCE, run as _run
except ImportError:  # pragma: no cover
    from test_cli import RATES, SOURCE, run as _run


class FaceGateQcTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.d = Path(tmp.name)
        self.root = self.d / "titles" / "selfish-giant"
        self.src = self.d / "selfish-giant.json"
        self.src.write_text(json.dumps(SOURCE), encoding="utf-8")
        (self.d / "rates.json").write_text(json.dumps(RATES), encoding="utf-8")
        score_gate = mock.patch.object(cli, "_film_score_gate", return_value={})   # film-score has its own tests
        score_gate.start()
        self.addCleanup(score_gate.stop)

    def init_and_plan(self):
        self.assertEqual(_run("init", "--pipeline", "legacy", self.src, "--root", self.root)[0], 0)
        self.assertEqual(_run("plan", "--root", self.root)[0], 0)

    def test_qc_fails_a_double_pupil_and_lists_it(self):
        _shots_film(self, face(right="two"))
        code, out = _run("qc", "--root", self.root)
        self.assertEqual(code, 5, out)
        report = json.loads((self.root / "qc" / "report.json").read_text())
        item = report["items"]["film-01"]
        self.assertEqual(item["checks"]["faces"], "fail")
        self.assertIn("film-01:faces", report["failed"])
        flagged = item["faces"]["flagged"]
        self.assertEqual([(f["shot"], f["key"], f["kind"], f["severity"]) for f in flagged],
                         [(1, "s1-1", "double_pupil", "fail")])
        self.assertEqual(item["faces"]["sheets"]["s1"], "qc/s1-faces.jpg")
        self.assertTrue((self.root / "qc" / "s1-faces.jpg").is_file())
        self.assertTrue((self.root / "qc" / "faces" / "s1" / "s1-1.face.json").is_file())
        self.assertIn("FACE FAIL s1 shot 1 s1-1", out)

    def test_qc_passes_a_double_pupil_with_a_recorded_override(self):
        _shots_film(self, face(right="two"), {"faces:s1-1": "owner: a reflection on her eye, not a pupil"})
        _run("qc", "--root", self.root)
        report = json.loads((self.root / "qc" / "report.json").read_text())
        item = report["items"]["film-01"]
        self.assertEqual(item["checks"]["faces"], "pass")
        self.assertEqual(item["faces"]["flagged"][0]["override"], "owner: a reflection on her eye, not a pupil")
        self.assertTrue(any("override" in a for a in report["advisory_only"]))

    def test_qc_fails_a_missing_pupil_on_a_still(self):
        _shots_film(self, face(left="none"))
        code, _ = _run("qc", "--root", self.root)
        report = json.loads((self.root / "qc" / "report.json").read_text())
        self.assertEqual(code, 5)
        self.assertEqual(report["items"]["film-01"]["checks"]["faces"], "fail")
        self.assertEqual([(f["kind"], f["severity"]) for f in report["items"]["film-01"]["faces"]["flagged"]],
                         [("missing_pupil", "fail")])

    def test_a_qc_rerun_keeps_the_faceless_declaration_of_an_earlier_facegate(self):
        """`facegate --expect-no-face` declares a shot faceless; a later qc rewrites the same verdict file, and it must
        still say expect_no_face (a plain verdict would hold the release pack). A shot never declared stays plain."""
        _shots_film(self, Image.new("RGB", (320, 180), WALL))
        verdict = self.root / "qc" / "faces" / "s1" / "s1-1.face.json"
        _run("qc", "--root", self.root)
        self.assertFalse(json.loads(verdict.read_text())["expect_no_face"])      # never declared: a plain verdict
        code, out = _run("facegate", self.root / "film" / "film-01" / "stills" / "s1-1.png", "--out",
                         verdict.parent, "--expect-no-face")
        self.assertEqual(code, 0, out)
        self.assertTrue(json.loads(verdict.read_text())["expect_no_face"])
        _run("qc", "--root", self.root)
        doc = json.loads(verdict.read_text())
        self.assertTrue(doc["expect_no_face"] and doc["pass"] and doc["faces_found"] == 0, doc)

    def test_a_qc_rerun_still_fails_a_declared_faceless_shot_that_shows_a_face(self):
        _shots_film(self, face())
        verdict = self.root / "qc" / "faces" / "s1" / "s1-1.face.json"
        _run("facegate", self.root / "film" / "film-01" / "stills" / "s1-1.png", "--out", verdict.parent,
             "--expect-no-face")
        code, out = _run("qc", "--root", self.root)
        doc = json.loads(verdict.read_text())
        self.assertTrue(doc["expect_no_face"] and doc["pass"] is False and doc["faces_found"] == 1, doc)

    def test_qc_faces_review_is_advisory(self):
        _shots_film(self, face(glow=True))
        _run("qc", "--root", self.root)
        report = json.loads((self.root / "qc" / "report.json").read_text())
        self.assertEqual(report["items"]["film-01"]["checks"]["faces"], "pass")
        self.assertTrue(any("FACE REVIEW" in a and "glow" in a for a in report["advisory_only"]))

    def test_qc_lists_a_shot_with_a_character_but_no_face_judged(self):
        """I1: the shot plan names a character, the still shows none the gate can judge: not a silent pass."""
        _shots_film(self, Image.new("RGB", (320, 180), WALL), shot_extra={"bible_refs": ["hemshashi"],
                                                                            "framing": "close-up"})
        code, out = _run("qc", "--root", self.root)
        report = json.loads((self.root / "qc" / "report.json").read_text())
        faces = report["items"]["film-01"]["faces"]
        self.assertEqual(faces["items"]["s1-1"]["verdict"], "review")
        self.assertEqual(faces["not_judged"], ["s1 shot 1 s1-1"])
        self.assertTrue(any("NOT JUDGED" in a for a in report["advisory_only"]))
        self.assertIn("FACE NOT JUDGED s1 shot 1 s1-1", out)

    def test_qc_judges_the_media_recorded_in_the_cut_and_fails_a_stale_cut(self):
        """I3: the cut was assembled with a double-pupil still; the pick was then replaced by a clean one without
        rebuilding. qc judges the recorded still (it fails) and reports the stale cut."""
        cut = self.d / "cut-still.png"
        face(right="two").save(cut)
        rel = Path("stills") / "old" / "s1-1--c1.png"
        _shots_film(self, face(), face_media=[{"scene": "s1", "shot": 1, "kind": "still", "key": "s1-1",
                                               "path": rel.as_posix(), "sha256": facegate.sha256_file(cut),
                                               "expect_face": False}])
        (self.root / rel).parent.mkdir(parents=True)
        (self.root / rel).write_bytes(cut.read_bytes())
        code, out = _run("qc", "--root", self.root)
        self.assertEqual(code, 5, out)
        faces = json.loads((self.root / "qc" / "report.json").read_text())["items"]["film-01"]["faces"]
        self.assertEqual([f["kind"] for f in faces["flagged"]], ["double_pupil"])     # the cut's still, not the pick
        self.assertEqual(len(faces["stale"]), 1)
        self.assertIn("FACE STALE s1 shot 1", out)
        (self.root / rel).write_bytes(b"changed")                                   # the recorded media is gone
        _run("qc", "--root", self.root)
        report = json.loads((self.root / "qc" / "report.json").read_text())
        self.assertIn("changed since the cut was assembled", report["items"]["film-01"]["not_run"]["faces"])

    def test_a_legacy_cut_is_not_run_until_rebuilt_even_on_clean_picks(self):
        """Minor (facegate review): a cut assembled before the face media record never passes faces on the current
        picks, which need not be what the cut shows; it says not_run until film --shots rebuilds it."""
        _shots_film(self, face(), legacy=True)
        code, out = _run("qc", "--root", self.root)
        self.assertEqual(code, 5, out)
        report = json.loads((self.root / "qc" / "report.json").read_text())
        item = report["items"]["film-01"]
        self.assertNotIn("faces", item["checks"])
        self.assertIn("predates the face media record", item["not_run"]["faces"])
        self.assertIn("film-01:not_run:faces", report["failed"])
        self.assertIn("rebuild", item["faces"]["judged"])

    def test_a_pick_outside_the_root_is_judged_not_a_traceback(self):
        """Minor (facegate review): relative_to raised ValueError for a picked file outside the title root."""
        outside = self.d / "elsewhere" / "s1-1.png"
        outside.parent.mkdir()
        face(right="two").save(outside)
        self.init_and_plan()
        rec = Record.load(self.root)
        self.assertEqual(cli._root_path(rec, outside), outside.resolve().as_posix())
        self.assertEqual(cli._root_path(rec, self.root / "a" / "b.png"), "a/b.png")
        res = cli._scene_faces(rec, "film-01", "s1", [{"scene": "s1", "shot": 1, "kind": "still", "key": "s1-1",
                                                       "path": cli._root_path(rec, outside),
                                                       "sha256": facegate.sha256_file(outside), "expect_face": False}])
        self.assertEqual(res["fails"], ["s1-1"])
        self.assertTrue(Path(res["items"]["s1-1"]["face_json"]).is_relative_to(self.root.resolve()) or
                        res["items"]["s1-1"]["face_json"].startswith("qc/"))

    def test_qc_faces_not_run_when_a_shot_has_no_media(self):
        _shots_film(self, face())
        (self.root / "film" / "film-01" / "stills" / "s1-1.png").unlink()
        _run("qc", "--root", self.root)
        report = json.loads((self.root / "qc" / "report.json").read_text())
        self.assertIn("faces", report["items"]["film-01"]["not_run"])
        self.assertIn("film-01:not_run:faces", report["failed"])


@unittest.skipUnless(TAKE_9P.is_file() and STILL_9.is_file(), "scene 14 evidence is local production media")
class SceneFourteenEvidenceTests(unittest.TestCase):
    """28 Nov 2026: the owner saw two pupils in the veiled mother's eye at 0:51 of scene 14 v7 (shot 11, 2.3 s into
    take f01s014-9p, about frame 55). The take's start still carries the same double pupil (FLUX drew it; Wan kept
    it), so it is flagged too; take 14x of the same mother is clean."""

    def test_take_9p_fails_around_the_frames_the_owner_saw(self):
        self.assertEqual(facegate.sha256_file(TAKE_9P), SHA_9P)
        r = facegate.check(TAKE_9P)
        self.assertFalse(r["pass"])
        dbl = [f for f in r["findings"] if f["kind"] == "double_pupil" and f["severity"] == "fail"]
        self.assertTrue(dbl)
        frames = set(dbl[0]["frames"])
        self.assertTrue({50, 54, 56, 60} <= frames, sorted(frames))
        self.assertGreaterEqual(len(frames), 40)

    def test_start_still_carries_the_same_double_pupil(self):
        r = facegate.check(STILL_9)
        self.assertEqual([(f["kind"], f["severity"]) for f in r["findings"]], [("double_pupil", "fail")])

    @unittest.skipUnless(STILL_9_FIXED.is_file(), "the retouched start still is local production media")
    def test_retouched_start_still_passes(self):
        r = facegate.check(STILL_9_FIXED, expect_face=True)
        self.assertTrue(r["pass"] and not r["needs_review"], r["notes"])
        self.assertEqual(r["face_frames"], 1)

    @unittest.skipUnless(TAKE_14X.is_file(), "take 14x is local production media")
    def test_take_14x_of_the_same_mother_passes(self):
        r = facegate.check(TAKE_14X)
        self.assertTrue(r["pass"], r["notes"])
        self.assertFalse([f for f in r["findings"] if f["kind"] == "double_pupil"])


# ---- Task 12: the calibration note moved to references/calibration/face-thresholds.json "provenance"
FROZEN_CALIBRATION = (
    '28 Nov 2026, scene 14 v7: take f01s014-9p (the veiled mother, two pupils in her left eye) fails '
    "in 53 of 61 sampled frames (0-106, the owner's 0:51 is about frame 55); its start still "
    'pilot/v6/art/f01s014-9.png has the same double pupil (FLUX drew it, Wan kept it) and fails too; '
    "takes 12a, 13s, 13t, 14x and the scene's other picked stills raise nothing; the pale cyan LED of "
    'the original take 12a and of anchor-hem.png is a glow. False-positive sweep over 406 other '
    'stills and pilot takes of both titles (r9 candidates, pilot clips): see '
    'references/film-recipe.md. 28 Nov 2026 (hardening): the labelled scene 14 set '
    'references/calibration/scene14-labels.json (9p, 9q, start still 9 and Selfish Giant '
    'f01s002-2--c1 fail; the one-pupil still, 14y frames 66-70 and 9r frames 78-120 pass) is caught '
    'with no false alarm by these thresholds (eav calibrate, '
    'references/calibration/face-thresholds.json). Uncalibrated beyond that evidence.')


class CalibrationNoteTest(unittest.TestCase):
    def test_facegate_note_byte_identical(self):
        self.assertEqual(facegate.calibration_note(), FROZEN_CALIBRATION)

    def test_note_is_what_a_check_records(self):
        with mock.patch.object(facegate, "_read_still", return_value=np.zeros((20, 20, 3), np.uint8)), \
                tempfile.TemporaryDirectory() as t:
            p = Path(t) / "x.png"
            Image.new("RGB", (20, 20)).save(p)
            self.assertEqual(facegate.check(p)["calibration"], FROZEN_CALIBRATION)

    def test_calibration_record_still_matches_the_gate_code(self):
        """The recorded code_sha256 follows facegate.py: an edit to the module must refresh the record."""
        st = calibrate.status("face", dict(facegate.THRESHOLDS))
        self.assertTrue(st["thresholds_calibrated"], st)


if __name__ == "__main__":
    unittest.main()
