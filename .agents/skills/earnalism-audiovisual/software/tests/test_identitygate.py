"""Character-consistency (identity) gate: pinned weights, measures relative to the face box, the anchor-and-majority
verdict, not_run on a missing anchor, caching and the contact sheet. No network and no weights: a fake backend finds
the synthetic faces drawn here."""
import hashlib
import io
import json
import subprocess
import tempfile
import unittest
from pathlib import Path

import numpy as np

try:
    import cv2
except ImportError:  # pragma: no cover
    cv2 = None

from eav import identitygate as ig

COMMIT = "48b10fa505aeb51fbd127fc60a5c660040e823b7"
SKIN = (160, 190, 230)          # BGR, low saturation: neither gold nor red
SKIN2 = (150, 175, 215)         # a second character's skin
BOX = (280, 100, 80, 100)
IVORY = (225, 240, 245)
RED = (30, 30, 200)


def gold_bgr():
    return tuple(int(v) for v in cv2.cvtColor(np.uint8([[[22, 210, 230]]]), cv2.COLOR_HSV2BGR)[0, 0])


def landmarks(box):
    x, y, w, h = box
    return ((x + 0.25 * w, y + 0.35 * h), (x + 0.75 * w, y + 0.35 * h), (x + 0.5 * w, y + 0.55 * h),
            (x + 0.3125 * w, y + 0.75 * h), (x + 0.6875 * w, y + 0.75 * h))


def draw(img, box=BOX, r=3, torso=IVORY, border=6, skin=SKIN):
    """One person: torso below the face (an ivory torso gets a red border), gold ear discs of radius r beside it."""
    x, y, w, h = box
    tx0, tx1, ty0 = int(x - 0.5 * w), int(x + 1.5 * w), int(y + h)
    if torso == IVORY and border:
        cv2.rectangle(img, (tx0, ty0), (tx1, img.shape[0] - 1), RED, -1)
        cv2.rectangle(img, (tx0 + border, ty0 + border), (tx1 - border, img.shape[0] - 1), torso, -1)
    else:
        cv2.rectangle(img, (tx0, ty0), (tx1, img.shape[0] - 1), torso, -1)
    cv2.rectangle(img, (x, y), (x + w - 1, y + h - 1), skin, -1)
    ey = int(y + 0.6 * h)
    for cx in (int(x - 0.05 * w), int(x + 1.05 * w)):
        cv2.circle(img, (cx, ey), r, gold_bgr(), -1)
    return img


def picture(*people, size=(480, 640)):
    img = np.full((size[0], size[1], 3), 120, np.uint8)
    for p in people:
        draw(img, **p)
    return img


class FakeBackend:
    """Finds the drawn skin rectangles; embeds by skin colour (one unit vector per character)."""
    models = {"yunet": "y" * 64, "sface": "s" * 64}

    def __init__(self, skins=(SKIN, SKIN2), tol=12, empty=False):
        self.skins, self.tol, self.empty, self.calls = skins, tol, empty, 0

    def detect(self, img):
        self.calls += 1
        if self.empty:
            return []
        faces = []
        for s in self.skins:
            lo = np.clip(np.array(s) - self.tol, 0, 255).astype(np.uint8)
            hi = np.clip(np.array(s) + self.tol, 0, 255).astype(np.uint8)
            n, _, st, _ = cv2.connectedComponentsWithStats(cv2.inRange(img, lo, hi), connectivity=8)
            for i in range(1, n):
                x, y, w, h, a = (int(v) for v in st[i])
                if a > 2000:
                    faces.append({"box": (x, y, w, h), "landmarks": landmarks((x, y, w, h)), "score": 0.9})
        return sorted(faces, key=lambda f: f["box"])

    def embed(self, img, face):
        x, y, w, h = (int(v) for v in face["box"])
        mean = img[y + h // 2, x + w // 2].astype(float)
        d = [float(np.abs(mean - np.array(s)).sum()) for s in self.skins]
        v = np.zeros(4)
        v[int(np.argmin(d))] = 1.0
        return v


def write(path, img):
    cv2.imwrite(str(path), img)
    return {"path": str(path), "sha256": hashlib.sha256(Path(path).read_bytes()).hexdigest()}


@unittest.skipIf(cv2 is None, "OpenCV is not importable")
class Base(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.d = Path(tmp.name)

    def still(self, name, **person):
        f = write(self.d / f"{name}.png", picture(person))
        return {"key": name, "kind": "still", **f}

    def anchor(self, name="anchor", box=None, **person):
        f = write(self.d / f"{name}.png", picture(person))
        return {**f, "face_box": list(box or BOX)}

    def shot(self, n, *media, refs=("mother",)):
        return {"shot": n, "refs": list(refs), "media": list(media)}

    def judge(self, shots, anchors, backend=None):
        return ig.judge_scene("s1", shots, anchors, backend or FakeBackend())

    def verdicts(self, doc, char="mother"):
        return {s["shot"]: s for s in doc["characters"][char]["shots"]}


class ModelTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.d = Path(tmp.name)

    def test_models_file_pins_url_sha256_size_and_licence(self):
        m = ig.load_models()
        self.assertEqual(sorted(m), ["sface", "yunet"])
        for v in m.values():
            self.assertIn(COMMIT, v["url"])
            self.assertTrue(v["url"].startswith("https://media.githubusercontent.com/media/opencv/opencv_zoo/"))
        self.assertEqual(m["yunet"]["sha256"], "ebafce4e3c118d6554634be5c27ab333b4c047a9a8c3faf1d7cf93101c22f0f0")
        self.assertEqual(m["sface"]["sha256"], "0ba9fbfa01b5270c96627c4ef784da859931e02f04419c829e83484087c34e79")
        self.assertEqual((m["yunet"]["size"], m["sface"]["size"]), (229738, 38696353))
        self.assertEqual((m["yunet"]["licence"], m["sface"]["licence"]), ("MIT", "Apache-2.0"))

    def models_file(self, data, name="tiny"):
        sha = hashlib.sha256(data).hexdigest()
        p = self.d / "models.txt"
        p.write_text(f"{name} https://example.invalid/{name}.onnx sha256={sha} size={len(data)}  # MIT (x); test\n")
        return p, sha

    def test_fetch_verifies_sha256_and_renames_atomically(self):
        data = b"weights" * 1000
        mf, sha = self.models_file(data)
        seen = []

        def opener(url, *a, **kw):
            seen.append(url)
            return io.BytesIO(data)
        dest = self.d / "models"
        out = ig.fetch(dest, opener=opener, models_file=mf)
        self.assertEqual(out, [dest / f"tiny-{sha[:12]}.onnx"])
        self.assertEqual(out[0].read_bytes(), data)
        self.assertEqual(seen, ["https://example.invalid/tiny.onnx"])
        self.assertEqual(list(dest.glob("*.part")), [])
        self.assertEqual(ig.fetch(dest, opener=lambda *a, **k: self.fail("downloaded twice"), models_file=mf), out)

    def test_fetch_mismatch_deletes_partial_and_raises(self):
        mf, _ = self.models_file(b"weights" * 1000)
        dest = self.d / "models"
        with self.assertRaisesRegex(ValueError, "sha256"):
            ig.fetch(dest, opener=lambda *a, **k: io.BytesIO(b"other!!" * 1000), models_file=mf)
        self.assertEqual(list(dest.iterdir()), [])

    @unittest.skipIf(cv2 is None, "OpenCV is not importable")
    def test_opencv_backend_refuses_missing_or_wrong_weights(self):
        with self.assertRaises(ig.ModelsMissing):
            ig.OpenCVBackend(self.d)
        m = ig.load_models()
        for name, v in m.items():
            (self.d / f"{name}-{v['sha256'][:12]}.onnx").write_bytes(b"not the weights")
        with self.assertRaisesRegex(ig.ModelsMissing, "sha256"):
            ig.OpenCVBackend(self.d)

    def test_model_dir_follows_the_environment(self):
        import os
        from unittest import mock
        with mock.patch.dict(os.environ, {"EAV_MODEL_DIR": str(self.d)}):
            self.assertEqual(ig.model_dir(), self.d)
        with mock.patch.dict(os.environ, {}, clear=True):
            self.assertEqual(ig.model_dir(), ig.REPO / "production" / "audiovisual" / "models")


class MeasureTests(Base):
    def measure(self, **person):
        img = picture(person)
        face = FakeBackend().detect(img)[0]
        return ig.measure(img, face, FakeBackend())

    def test_ear_gold_grows_with_disc_size(self):
        big, small = self.measure(r=14)["ear_gold"], self.measure(r=3)["ear_gold"]
        self.assertGreater(big, small)
        self.assertGreater(big / small, 4)

    def test_torso_red_reads_blouse_colour(self):
        self.assertGreater(self.measure(torso=RED)["torso_red"], 0.8)
        self.assertLess(self.measure(torso=IVORY, border=6)["torso_red"], 0.2)

    def test_measure_keys(self):
        m = self.measure()
        self.assertEqual(set(m), {"ear_gold", "torso_red", "bindi_area", "bindi_fill", "torso_hue", "face_ratio",
                                  "frontal", "embedding"})
        self.assertEqual(len(m["torso_hue"]), 12)
        self.assertTrue(m["frontal"])
        self.assertEqual(m["face_ratio"], round(40 / 40, 4))

    def test_ear_ratio_floor(self):
        t = ig.THRESHOLDS
        c = ig.compare({"ear_gold": 0.001, "torso_red": 0.1}, {"ear_gold": 0.002, "torso_red": 0.1}, t)
        self.assertEqual(c["ear_ratio"], 1.0)
        self.assertEqual(c["off"], [])
        c = ig.compare({"ear_gold": 0.001, "torso_red": 0.1}, {"ear_gold": 0.02, "torso_red": 0.3}, t)
        self.assertEqual(c["off"], ["ear_ratio", "torso_red_delta"])


class VerdictTests(Base):
    def test_off_anchor_only_is_review(self):
        shots = [self.shot(n, self.still(f"s{n}", r=3)) for n in (7, 10, 11)]
        doc = self.judge(shots, {"mother": self.anchor(r=14)})
        self.assertIsNone(doc["not_run"])
        for n, s in self.verdicts(doc).items():
            self.assertEqual(s["verdict"], "review", n)
            self.assertIn("ear_ratio vs anchor", " ".join(s["reasons"]))

    def test_mismatch_against_anchor_and_majority_fails(self):
        shots = [self.shot(7, self.still("s7", r=3)), self.shot(10, self.still("s10", r=3)),
                 self.shot(11, self.still("s11", r=14, torso=RED))]
        doc = self.judge(shots, {"mother": self.anchor(r=3)})
        v = self.verdicts(doc)
        self.assertEqual(v[11]["verdict"], "fail")
        self.assertIn("ear_ratio", v[11]["vs_anchor"]["off"])
        self.assertIn("torso_red_delta", v[11]["vs_anchor"]["off"])
        self.assertIn(v[7]["verdict"], ("review", "pass"))
        self.assertIn(v[10]["verdict"], ("review", "pass"))
        self.assertEqual(sorted(v[11]["vs_shots"]), ["10", "7"])

    def test_single_other_shot_needs_both(self):
        shots = [self.shot(1, self.still("a", r=14)), self.shot(2, self.still("b", r=14))]
        doc = self.judge(shots, {"mother": self.anchor(r=3)})
        for s in self.verdicts(doc).values():
            self.assertEqual(s["verdict"], "review")
        shots = [self.shot(1, self.still("a", r=3)), self.shot(2, self.still("c", r=14))]
        v = self.verdicts(self.judge(shots, {"mother": self.anchor(r=3)}))
        self.assertEqual((v[1]["verdict"], v[2]["verdict"]), ("review", "fail"))

    def test_no_face_is_review_not_pass(self):
        shots = [self.shot(1, self.still("a"))]
        backend = FakeBackend()
        anchors = {"mother": self.anchor()}
        self.assertEqual(self.verdicts(ig.judge_scene("s1", shots, anchors, backend))[1]["verdict"], "pass")

        class NoShotFace(FakeBackend):   # the anchor (judged first) has its face; the shot has none
            def detect(self, img):
                faces = super().detect(img)
                return faces if self.calls == 1 else []
        doc = ig.judge_scene("s1", shots, anchors, NoShotFace())
        s = self.verdicts(doc)[1]
        self.assertEqual(s["verdict"], "review")
        self.assertIn("no face found", s["reasons"])

    def test_take_with_one_face_frame_is_review_not_pass(self):
        frames = self.d / "frames"
        frames.mkdir()
        for i in range(24):
            img = picture({}) if i == 12 else np.full((480, 640, 3), 120, np.uint8)
            cv2.imwrite(str(frames / f"{i:03d}.png"), img)
        mp4 = self.d / "take.mp4"
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-framerate", "24", "-i", str(frames / "%03d.png"),
                        "-c:v", "libx264", "-qp", "0", "-pix_fmt", "yuv444p", str(mp4)], check=True)
        media = {"key": "take", "kind": "clip", "path": str(mp4), "sha256": hashlib.sha256(mp4.read_bytes()).hexdigest()}
        doc = self.judge([self.shot(1, media)], {"mother": self.anchor()})
        s = self.verdicts(doc)[1]
        self.assertEqual(s["verdict"], "review")
        self.assertIn("fewer than 2 judged frames", s["reasons"])
        self.assertEqual(s["media"][0]["frames"], [2, 12, 21])

    def take(self, name, face_frames):
        frames = self.d / f"frames-{name}"
        frames.mkdir()
        for i in range(24):
            img = picture({}) if i in face_frames else np.full((480, 640, 3), 120, np.uint8)
            cv2.imwrite(str(frames / f"{i:03d}.png"), img)
        mp4 = self.d / f"{name}.mp4"
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-framerate", "24", "-i", str(frames / "%03d.png"),
                        "-c:v", "libx264", "-qp", "0", "-pix_fmt", "yuv444p", str(mp4)], check=True)
        return {"key": name, "kind": "clip", "path": str(mp4), "sha256": hashlib.sha256(mp4.read_bytes()).hexdigest()}

    def test_two_take_shot_with_a_faceless_take_is_review_not_pass(self):
        """Fix round 1: a chain of two takes, both on screen; the second has no face. The first alone never passes
        the shot."""
        a, b = self.take("a", range(24)), self.take("b", ())
        doc = self.judge([self.shot(1, a, b)], {"mother": self.anchor()})
        s = self.verdicts(doc)[1]
        self.assertEqual(s["verdict"], "review")
        self.assertIn("no face found in b", s["reasons"])
        self.assertEqual(s["measures"]["ear_gold"], doc["characters"]["mother"]["anchor"]["measures"]["ear_gold"])
        doc = self.judge([self.shot(1, a, self.still("st"))], {"mother": self.anchor()})
        self.assertEqual(self.verdicts(doc)[1]["verdict"], "pass")        # both media measured: a pass stands
        doc = self.judge([self.shot(1, self.still("st"), self.take("c", ()))], {"mother": self.anchor()})
        self.assertEqual(self.verdicts(doc)[1]["verdict"], "review")

    def test_backend_or_decoder_errors_are_not_run_or_review_never_a_crash(self):
        class Broken(FakeBackend):
            def __init__(self, fail_on):
                super().__init__()
                self.fail_on = fail_on

            def detect(self, img):
                faces = super().detect(img)
                if self.calls >= self.fail_on:
                    raise cv2.error("dnn: broken")
                return faces
        doc = self.judge([self.shot(1, self.still("x"))], {"mother": self.anchor()}, Broken(1))
        self.assertRegex(doc["not_run"], "anchor")
        doc = self.judge([self.shot(1, self.still("x"))], {"mother": self.anchor()}, Broken(2))
        s = self.verdicts(doc)[1]
        self.assertEqual(s["verdict"], "review")
        self.assertTrue(any("broken" in r for r in s["reasons"]), s["reasons"])
        from unittest import mock
        d, anchor = self.take("d", range(24)), self.anchor()
        with mock.patch.object(subprocess, "run", side_effect=FileNotFoundError("ffprobe")):   # ffmpeg absent
            doc = self.judge([self.shot(1, d)], {"mother": anchor})
        self.assertEqual(self.verdicts(doc)[1]["verdict"], "review")

    def test_anchor_face_box_selects_the_named_face(self):
        two = picture({"box": (60, 100, 120, 140), "r": 3, "skin": SKIN2}, {"box": (420, 100, 80, 100), "r": 14})
        a = {**write(self.d / "two.png", two), "face_box": [420, 100, 80, 100]}
        doc = self.judge([self.shot(1, self.still("x", r=14))], {"mother": a})
        anchor = doc["characters"]["mother"]["anchor"]
        self.assertEqual(anchor["face"], [420, 100, 80, 100])
        self.assertGreater(anchor["measures"]["ear_gold"], 0.05)       # the right face's large disc
        self.assertEqual(self.verdicts(doc)[1]["verdict"], "pass")

    def test_anchor_face_box_without_match_is_not_run(self):
        a = self.anchor(box=(0, 0, 40, 40))
        doc = self.judge([self.shot(1, self.still("x"))], {"mother": a})
        self.assertRegex(doc["not_run"], "anchor")

    def test_missing_anchor_file_is_not_run(self):
        doc = self.judge([self.shot(1, self.still("x"))], {})
        self.assertRegex(doc["not_run"], "anchor_file")
        changed = self.anchor()
        Path(changed["path"]).write_bytes(Path(changed["path"]).read_bytes() + b"x")
        doc = self.judge([self.shot(1, self.still("x"))], {"mother": changed})
        self.assertRegex(doc["not_run"], "sha256")

    def test_multi_ref_shot_assigns_faces_by_embedding(self):
        img = picture({"box": (80, 100, 80, 100), "r": 3, "skin": SKIN},
                      {"box": (420, 100, 80, 100), "r": 14, "skin": SKIN2, "torso": RED})
        both = {"key": "both", "kind": "still", **write(self.d / "both.png", img)}
        anchors = {"mother": self.anchor("am", r=3),
                   "girl": {**write(self.d / "ag.png", picture({"r": 14, "skin": SKIN2, "torso": RED})),
                            "face_box": list(BOX)}}
        doc = self.judge([self.shot(1, both, refs=("mother", "girl"))], anchors)
        m = self.verdicts(doc, "mother")[1]
        g = self.verdicts(doc, "girl")[1]
        self.assertEqual(m["face"], [80, 100, 80, 100])
        self.assertEqual(g["face"], [420, 100, 80, 100])
        self.assertEqual((m["verdict"], g["verdict"]), ("pass", "pass"))

    def test_identity_cos_and_face_ratio_never_decide(self):
        class Odd(FakeBackend):
            def detect(self, img):
                faces = super().detect(img)
                if self.calls > 1:   # the shot's face: other landmarks (narrow face) and another embedding
                    for f in faces:
                        x, y, w, h = f["box"]
                        lm = list(f["landmarks"])
                        lm[3] = (lm[3][0], y + 0.95 * h)
                        lm[4] = (lm[4][0], y + 0.95 * h)
                        f["landmarks"] = tuple(lm)
                        f["odd"] = True
                return faces

            def embed(self, img, face):
                v = np.zeros(4)
                v[3 if face.get("odd") else 0] = 1.0
                return v
        doc = self.judge([self.shot(1, self.still("x"))], {"mother": self.anchor()}, Odd())
        s = self.verdicts(doc)[1]
        self.assertEqual(s["verdict"], "pass")
        self.assertEqual(s["vs_anchor"]["identity_cos"], 0.0)
        self.assertEqual(s["vs_anchor"]["face_ratio_delta"], 0.5)
        self.assertIn("identity_cos", s["vs_anchor"])


class GateTests(Base):
    def setup_gate(self):
        shots = [self.shot(7, self.still("s7", r=3)), self.shot(10, self.still("s10", r=3)),
                 self.shot(11, self.still("s11", r=14, torso=RED))]
        return shots, {"mother": self.anchor(r=3)}

    def test_results_are_deterministic_and_cached(self):
        shots, anchors = self.setup_gate()
        out = self.d / "qc" / "identity"
        b1 = FakeBackend()
        r1 = ig.gate(self.d, "s1", shots, anchors, out, backend=b1)
        first = (out / "s1.json").read_bytes()
        self.assertGreater(b1.calls, 0)
        self.assertIsNone(r1["not_run"])
        self.assertEqual(json.loads(first)["schema"], "earnalism.audiovisual-identity.v1")
        b2 = FakeBackend()
        r2 = ig.gate(self.d, "s1", shots, anchors, out, backend=b2, reuse=True)
        self.assertEqual(b2.calls, 0)
        self.assertEqual((out / "s1.json").read_bytes(), first)
        self.assertEqual(r1["characters"], r2["characters"])
        cached = sorted(p.name for p in (out / "cache" / "s1").iterdir())
        self.assertEqual(len(cached), 2)    # by sha256: the anchor, 7 and 10 are one picture; 11 is the other
        stale = out / "cache" / "s1" / "0000000000000000-0000000000000000.json"
        stale.write_text("{}")
        ig.gate(self.d, "s1", shots[:2], anchors, out, backend=FakeBackend())
        self.assertEqual(sorted(p.name for p in (out / "cache" / "s1").iterdir()),
                         [n for n in cached if n.startswith(anchors["mother"]["sha256"][:16])])   # 11's and the stale go
        ig.gate(self.d, "s1", shots, anchors, out, backend=FakeBackend())
        b3 = FakeBackend()
        ig.gate(self.d, "s1", shots, anchors, out, backend=b3, reuse=False)
        self.assertGreater(b3.calls, 0)
        self.assertEqual((out / "s1.json").read_bytes(), first)

    def test_sheet_written_with_borders(self):
        shots, anchors = self.setup_gate()
        out = self.d / "qc" / "identity"
        r = ig.gate(self.d, "s1", shots, anchors, out, backend=FakeBackend())
        sheet = out / "s1-mother.jpg"
        self.assertTrue(sheet.is_file())
        self.assertEqual(r["sheets"]["mother"], str(sheet))
        img = cv2.imread(str(sheet))
        row = 1 + [s["shot"] for s in r["characters"]["mother"]["shots"]].index(11)   # row 0 is the anchor
        y0 = row * ig.sheet_row_height()
        px = img[y0 + 2, 2].astype(int)
        self.assertTrue(np.all(np.abs(px - np.array([0, 0, 255])) <= 30), px)
        ok = img[2, 2].astype(int)                                                    # the anchor: no red border
        self.assertFalse(np.all(np.abs(ok - np.array([0, 0, 255])) <= 30), ok)


if __name__ == "__main__":
    unittest.main()
