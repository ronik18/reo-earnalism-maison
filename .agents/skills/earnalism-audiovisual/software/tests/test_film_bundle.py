"""bundle-film: SRT to VTT, faststart check and the Maison R2 film bundle."""
import contextlib
import hashlib
import io
import json
import subprocess
import tempfile
import unittest
import uuid
from pathlib import Path
from unittest import mock

from eav import cli, film_bundle
from eav.record import Record

SRT = "1\n00:00:00,000 --> 00:00:01,500\nHello there.\n\n2\n00:00:01,500 --> 00:00:03,250\nSecond cue.\n"
UNIT = str(uuid.uuid4())


def make_mp4(path, faststart=True, vcodec="libx264", acodec="aac", audio=True, subtitle=None):
    args = ["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "color=c=black:s=64x64:d=1:r=10"]
    if audio:
        args += ["-f", "lavfi", "-i", "sine=frequency=220:d=1"]
    if subtitle:   # the film --shots master carries its captions as a soft track too
        srt = Path(path).with_suffix(".in.srt")
        srt.write_text(SRT, encoding="utf-8")
        args += ["-i", str(srt), "-map", "0:v", "-map", "1:a", "-map", "2:s", "-c:s", subtitle]
    args += ["-c:v", vcodec, "-pix_fmt", "yuv420p"]
    if audio:
        args += ["-c:a", acodec]
    if faststart:
        args += ["-movflags", "+faststart"]
    subprocess.run([*args, str(path)], check=True)


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def make_root(tmp, qc="pass", qc_sha=None, **mp4_kw):
    root = Path(tmp) / "title"
    rec = Record.create(root, "t", {"language": "en"})
    out = root / "film" / "film-01"
    out.mkdir(parents=True)
    mp4 = out / "film-01.mp4"
    make_mp4(mp4, **mp4_kw)
    (out / "film-01.srt").write_text(SRT, encoding="utf-8")
    rec.add_artifact("subtitles", out / "film-01.srt", {"target": "film-01"})
    rec.add_artifact("film", mp4, {"target": "film-01"})
    rec.event("film", "assembled", {"target": "film-01"})
    if qc:
        report = root / "qc" / "report.json"
        report.parent.mkdir()
        report.write_text(json.dumps({"result": qc, "items": {"film-01": {
            "sha256": qc_sha or sha(mp4), "checks": {"loudness": qc}}}}), encoding="utf-8")
        rec.add_artifact("qc_report", report, {"failed": []})
        rec.event("qc", qc, {"failed": []})
    return root


def run(*argv):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        code = cli.main(list(argv))
    return code, buf.getvalue()


class SrtTests(unittest.TestCase):
    def test_srt_to_vtt_converts_timestamps(self):
        vtt = film_bundle.srt_to_vtt(SRT)
        self.assertTrue(vtt.startswith("WEBVTT\n\n"))
        self.assertIn("00:00:00.000 --> 00:00:01.500", vtt)
        self.assertIn("00:00:01.500 --> 00:00:03.250", vtt)
        self.assertLess(vtt.index("Hello there."), vtt.index("Second cue."))
        self.assertNotIn(",", vtt.replace("Hello there.", ""))

    def test_srt_to_vtt_refuses_empty(self):
        for text in ("", "  \n\n"):
            with self.assertRaises(ValueError):
                film_bundle.srt_to_vtt(text)


class ShotFilmSrtTests(unittest.TestCase):
    def test_bundle_film_reads_the_srt_the_shots_film_writes(self):
        from eav import film
        units = [{"unit_key": "a", "text": "প্রথম পরিচ্ছেদ।"}, {"unit_key": "b", "text": "ভোর হইল, পাখি ডাকিল।"}]
        timing = [{"unit_key": "a", "start": 0.0, "end": 2.2}, {"unit_key": "b", "start": 2.6, "end": 6.0}]
        srt = film.captions(timing, units, "bn", offset=4.0, fmt="srt")
        vtt = film_bundle.srt_to_vtt(srt)
        self.assertTrue(vtt.startswith("WEBVTT"))
        self.assertIn("00:00:04.000 --> ", vtt)
        self.assertIn("প্রথম পরিচ্ছেদ।", vtt)


class FaststartTests(unittest.TestCase):
    def test_is_faststart_true_for_faststart(self):
        with tempfile.TemporaryDirectory() as t:
            fast, slow = Path(t) / "f.mp4", Path(t) / "s.mp4"
            make_mp4(fast, True)
            make_mp4(slow, False)
            self.assertTrue(film_bundle.is_faststart(fast))
            self.assertFalse(film_bundle.is_faststart(slow))

    def test_refuses_non_faststart_mp4(self):
        with tempfile.TemporaryDirectory() as t:
            root = make_root(t, faststart=False)
            code, out = run("bundle-film", "--root", str(root), "--film", "film-01",
                            "--unit-id", UNIT, "--out", str(Path(t) / "b"))
            self.assertEqual(code, 2)
            self.assertIn("faststart", out)
            self.assertFalse((Path(t) / "b" / "film.json").exists())


class BundleTests(unittest.TestCase):
    def test_bundle_film_writes_manifest_with_hashes(self):
        with tempfile.TemporaryDirectory() as t:
            root = make_root(t)
            b = Path(t) / "b"
            code, out = run("bundle-film", "--root", str(root), "--film", "film-01",
                            "--unit-id", UNIT, "--out", str(b))
            self.assertEqual(code, 0, out)
            m = json.loads((b / "film.json").read_text())
            self.assertEqual(m["schema"], "earnalism.audiovisual-film-bundle.v1")
            (u,) = m["units"]
            self.assertEqual(u["unit_id"], UNIT)
            self.assertEqual((u["mp4"], u["vtt"]), ("film.mp4", "film.vtt"))
            self.assertEqual(u["mp4_sha256"], sha(b / "film.mp4"))
            self.assertEqual(u["vtt_sha256"], sha(b / "film.vtt"))
            self.assertEqual(u["bytes"], (b / "film.mp4").stat().st_size)
            self.assertAlmostEqual(u["duration_ms"], 1000, delta=150)
            self.assertTrue((b / "film.vtt").read_text().startswith("WEBVTT"))

    def test_bundle_film_refuses_without_qc(self):
        with tempfile.TemporaryDirectory() as t:
            root = make_root(t, qc=None)
            code, out = run("bundle-film", "--root", str(root), "--film", "film-01",
                            "--unit-id", UNIT, "--out", str(Path(t) / "b"))
            self.assertEqual(code, 2)
            self.assertIn("qc", out)

    def test_refuses_failed_qc_and_stale_qc_hash(self):
        with tempfile.TemporaryDirectory() as t:
            root = make_root(t, qc="fail")
            self.assertEqual(run("bundle-film", "--root", str(root), "--film", "film-01",
                                 "--unit-id", UNIT, "--out", str(Path(t) / "b"))[0], 2)
        with tempfile.TemporaryDirectory() as t:
            root = make_root(t, qc_sha="0" * 64)
            code, out = run("bundle-film", "--root", str(root), "--film", "film-01",
                            "--unit-id", UNIT, "--out", str(Path(t) / "b"))
            self.assertEqual(code, 2)
            self.assertIn("sha256", out)

    def test_refuses_wrong_streams_and_bad_unit_id(self):
        with tempfile.TemporaryDirectory() as t:
            root = make_root(t, audio=False)
            code, out = run("bundle-film", "--root", str(root), "--film", "film-01",
                            "--unit-id", UNIT, "--out", str(Path(t) / "b"))
            self.assertEqual(code, 2)
            self.assertIn("stream", out)
        with tempfile.TemporaryDirectory() as t:
            root = make_root(t)
            code, _ = run("bundle-film", "--root", str(root), "--film", "film-01",
                          "--unit-id", "nope", "--out", str(Path(t) / "b"))
            self.assertEqual(code, 2)

    def test_soft_caption_track_is_left_out_of_the_bundle(self):
        """The film --shots master carries its captions as a mov_text track; the bundle ships them as film.vtt and
        film.mp4 as one H.264 and one AAC stream, a stream copy (same duration), hashed as written."""
        with tempfile.TemporaryDirectory() as t:
            root = make_root(t, subtitle="mov_text")
            src = root / "film" / "film-01" / "film-01.mp4"
            b = Path(t) / "b"
            code, out = run("bundle-film", "--root", str(root), "--film", "film-01",
                            "--unit-id", UNIT, "--out", str(b))
            self.assertEqual(code, 0, out)
            kinds = sorted((s["codec_type"], s["codec_name"]) for s in film_bundle.probe(b / "film.mp4")["streams"])
            self.assertEqual(kinds, [("audio", "aac"), ("video", "h264")])
            self.assertTrue(film_bundle.is_faststart(b / "film.mp4"))
            (u,) = json.loads((b / "film.json").read_text())["units"]
            self.assertEqual(u["mp4_sha256"], sha(b / "film.mp4"))
            self.assertNotEqual(u["mp4_sha256"], sha(src))
            self.assertEqual(u["bytes"], (b / "film.mp4").stat().st_size)
            self.assertAlmostEqual(u["duration_ms"], 1000, delta=150)

    def test_other_extra_streams_still_refused(self):
        with tempfile.TemporaryDirectory() as t:
            root = make_root(t, subtitle="mov_text")
            with mock.patch.object(film_bundle, "SOFT_CAPTION_CODECS", ()):
                code, out = run("bundle-film", "--root", str(root), "--film", "film-01",
                                "--unit-id", UNIT, "--out", str(Path(t) / "b"))
            self.assertEqual(code, 2)
            self.assertIn("stream", out)

    def test_refuses_over_one_gib(self):
        with tempfile.TemporaryDirectory() as t:
            root = make_root(t)
            with mock.patch.object(film_bundle, "MAX_BYTES", 10):
                code, out = run("bundle-film", "--root", str(root), "--film", "film-01",
                                "--unit-id", UNIT, "--out", str(Path(t) / "b"))
            self.assertEqual(code, 2)
            self.assertIn("bytes", out)


def set_source(root, **kw):
    path = Path(root) / "record.json"
    doc = json.loads(path.read_text(encoding="utf-8"))
    doc["source"].update(kw)
    path.write_text(json.dumps(doc), encoding="utf-8")


def load_importer():
    """Root's real importer (operations/, a Django management command), read-only: the repo root goes on sys.path and
    Django is configured from config/settings.py. The skill is also used outside the repo, so a missing Django or
    checkout skips the test with the reason."""
    import os
    import sys
    repo = Path(__file__).resolve().parents[4]
    if not (repo / "operations" / "management" / "commands" / "attach_audiovisual_film.py").is_file():
        raise unittest.SkipTest("the Maison checkout (operations/) is not beside this skill")
    if str(repo) not in sys.path:
        sys.path.insert(0, str(repo))
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
    try:
        import django
        django.setup()
        from operations.management.commands import attach_audiovisual_film as importer
    except Exception as e:  # noqa: BLE001 - any import failure means the importer cannot run here
        raise unittest.SkipTest(f"root's importer cannot be imported offline: {e!r}") from None
    return importer


class DerivedLanguageBundleTests(unittest.TestCase):
    """R10 applied by root: a derived language's film bundle carries its language and the AI-translation label on the
    unit; a source-language bundle is byte-for-byte what it was."""

    def derived_root(self, t, lang="bn", **source):
        root = make_root(t)
        set_source(root, ai_translation=True, label="AI translation", **source)
        return root

    def bundle(self, root, name="b"):
        b = Path(root).parent / name
        code, out = run("bundle-film", "--root", str(root), "--film", "film-01", "--unit-id", UNIT, "--out", str(b))
        self.assertEqual(code, 0, out)
        return b, json.loads((b / "film.json").read_text(encoding="utf-8"))

    def test_derived_language_bundle_carries_language_and_label(self):
        with tempfile.TemporaryDirectory() as t:
            root = self.derived_root(t)
            _, manifest = self.bundle(root)
            u = manifest["units"][0]
            self.assertEqual(u["language"], "en")   # the child record's language (make_root records "en")
            self.assertEqual(u["ai_translation_label"], "AI translation")
            self.assertEqual(sorted(u), ["ai_translation_label", "bytes", "duration_ms", "language", "mp4",
                                         "mp4_sha256", "unit_id", "vtt", "vtt_sha256"])

    def test_source_language_bundle_unchanged_bytes(self):
        with tempfile.TemporaryDirectory() as t:
            mp4, srt = Path(t) / "f.mp4", Path(t) / "f.srt"
            make_mp4(mp4)
            srt.write_text(SRT, encoding="utf-8")
            plain = film_bundle.build(mp4, srt, UNIT, Path(t) / "y")
            none = film_bundle.build(mp4, srt, UNIT, Path(t) / "z", label=None)
            self.assertEqual(plain, none)
            self.assertEqual(sorted(plain["units"][0]), ["bytes", "duration_ms", "mp4", "mp4_sha256", "unit_id",
                                                         "vtt", "vtt_sha256"])
            self.assertEqual((Path(t) / "y" / "film.json").read_bytes(), (Path(t) / "z" / "film.json").read_bytes())
            self.assertEqual(json.dumps(plain, indent=2, sort_keys=True) + "\n",
                             (Path(t) / "y" / "film.json").read_text(encoding="utf-8"))
            # and through the CLI for an untranslated record: neither key
            root = make_root(t)
            set_source(root, ai_translation=False)
            _, manifest = self.bundle(root, "cli")
            self.assertNotIn("language", manifest["units"][0])
            self.assertNotIn("ai_translation_label", manifest["units"][0])

    def test_bundle_label_exactly_ai_translation(self):
        with tempfile.TemporaryDirectory() as t:
            mp4, srt = Path(t) / "f.mp4", Path(t) / "f.srt"
            make_mp4(mp4)
            srt.write_text(SRT, encoding="utf-8")
            m = film_bundle.build(mp4, srt, UNIT, Path(t) / "ok", label="AI translation", language="bn")
            self.assertEqual(m["units"][0]["ai_translation_label"], "AI translation")
            self.assertEqual(film_bundle.AI_TRANSLATION_LABEL, "AI translation")
            for i, (label, lang) in enumerate((("ai translation", "bn"), ("Machine translated", "bn"),
                                               ("AI translation", None), ("AI translation", ""), ("AI translation", 7),
                                               ("AI translation", "Bengali!"))):
                with self.subTest(label=label, lang=lang):
                    with self.assertRaises(ValueError):
                        film_bundle.build(mp4, srt, UNIT, Path(t) / f"bad{i}", label=label, language=lang)
                    self.assertFalse((Path(t) / f"bad{i}").exists())
            with self.assertRaises(ValueError):   # a language without its label is never emitted either
                film_bundle.build(mp4, srt, UNIT, Path(t) / "lonely", language="bn")

    def test_bundler_output_is_accepted_by_the_importer(self):
        importer = load_importer()
        from django.core.management.base import CommandError
        with tempfile.TemporaryDirectory() as t:
            root = self.derived_root(t)
            folder, manifest = self.bundle(root)
            self.assertEqual(manifest["units"][0]["ai_translation_label"], "AI translation")
            bundle = importer.read_film_bundle(folder)   # accepted, not raised
            item = bundle["units"][0]
            self.assertEqual((item["language"], item["ai_translation_label"]), ("en", "AI translation"))
            # a source-language bundle (no keys) is accepted too and records none
            src = make_root(Path(t) / "s")
            _, _ = self.bundle(src, "sb")
            plain = importer.read_film_bundle(Path(t) / "s" / "sb")
            self.assertFalse(plain["units"][0]["language"])
            # (a) the label on a film whose language is the edition's own locale is refused (preflight)
            live = mock.Mock()
            live.edition.locale = "en"
            live.units.all.return_value = [mock.Mock(id=UNIT, ordinal=1)]
            with self.assertRaises(CommandError):
                importer.Command().preflight(live, bundle)
            live.edition.locale = "bn"   # a different source locale: the label is not refused for this reason
            try:
                importer.Command().preflight(live, bundle)
            except CommandError as e:
                self.assertNotIn("source language", str(e))
            except Exception:  # noqa: BLE001 - later stages need a database; only the locale check matters here
                pass
            # (b) a wrong label string is refused by the reader
            doc = json.loads((folder / "film.json").read_text(encoding="utf-8"))
            doc["units"][0]["ai_translation_label"] = "AI Translation"
            (folder / "film.json").write_text(json.dumps(doc), encoding="utf-8")
            with self.assertRaises(CommandError):
                importer.read_film_bundle(folder)

    def test_an_untranslated_source_record_still_bundles(self):
        with tempfile.TemporaryDirectory() as t:
            root = make_root(t)
            set_source(root, ai_translation=False)
            code, out = run("bundle-film", "--root", str(root), "--film", "film-01", "--unit-id", UNIT,
                            "--out", str(Path(t) / "b"))
            self.assertEqual(code, 0, out)


if __name__ == "__main__":
    unittest.main()


class SceneVoiceDigestTests(unittest.TestCase):
    """Task 8: the film evidence draft names the narration the scene voices were cut from."""
    D1, D2 = "a" * 64, "b" * 64

    def voices(self, root, *specs):
        d = root / "film" / "film-01" / "voice"
        d.mkdir(parents=True, exist_ok=True)
        for sid, job, digest in specs:
            (d / f"{sid}.scene-voice.json").write_text(json.dumps(
                {"schema": cli.SCENE_VOICE_SCHEMA, "scene": sid, "target": "film-01", "job_id": job,
                 "takes_set_sha256": digest}), encoding="utf-8")

    def bundle(self, t):
        return run("bundle-film", "--root", str(Path(t) / "title"), "--film", "film-01", "--unit-id", UNIT,
                   "--out", str(Path(t) / "b"))

    def test_film_draft_names_scene_voice_digest(self):
        with tempfile.TemporaryDirectory() as t:
            root = make_root(t)
            self.voices(root, ("s1", "narration-x1", self.D1), ("s2", "narration-x1", self.D1))
            code, out = self.bundle(t)
            self.assertEqual(code, 0, out)
            draft = json.loads((root / "maison" / cli.EVIDENCE_DRAFT).read_text())
            self.assertEqual(draft["narration"], {"job_id": "narration-x1", "takes_set_sha256": self.D1})

    def test_film_draft_keeps_the_rest_of_an_existing_draft(self):
        with tempfile.TemporaryDirectory() as t:
            root = make_root(t)
            self.voices(root, ("s1", "narration-x1", self.D1))
            path = root / "maison" / cli.EVIDENCE_DRAFT
            path.parent.mkdir()
            path.write_text(json.dumps({"territories": [], "audio_sha256": ["x"]}), encoding="utf-8")
            self.assertEqual(self.bundle(t)[0], 0)
            draft = json.loads(path.read_text())
            self.assertEqual(draft["audio_sha256"], ["x"])
            self.assertEqual(draft["narration"]["job_id"], "narration-x1")

    def test_film_draft_refuses_mixed_scene_voices(self):
        for specs in ((("s1", "narration-x1", self.D1), ("s2", "narration-x2", self.D1)),
                      (("s1", "narration-x1", self.D1), ("s2", "narration-x1", self.D2))):
            with self.subTest(specs=specs), tempfile.TemporaryDirectory() as t:
                root = make_root(t)
                self.voices(root, *specs)
                code, out = self.bundle(t)
                self.assertEqual(code, 2, out)
                self.assertIn("scene-voice", out)
                self.assertFalse((Path(t) / "b").exists())
                self.assertFalse((root / "maison" / cli.EVIDENCE_DRAFT).exists())
