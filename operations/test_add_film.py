"""attach_audiovisual_film add-film and rollback-film (episodic films design §7.8; plan Tasks 9 and 12).

add-film puts a film onto a clone of a live revision that already offers owner-cleared audio and has no film. It
refuses by default: every check runs before any clone, upload or write. The live revision is never written; the
draft's audio (bytes, maps with chapters, evidence, clearance, sample) must equal the live audio before the draft is
offered, and publish needs a browser report covering audio_playback and video_playback (plus audio_preview when a
sample is carried). rollback-film builds a reader-and-audio revision from a live film revision; nothing is deleted.

Fixtures are synthetic, local-only test media (ffmpeg lavfi tone and colour), never release media.
"""
import hashlib
import json
import shutil
import subprocess
import tempfile
from pathlib import Path

from django.conf import settings
from django.core.management.base import CommandError
from django.db import connection, transaction
from django.test import TestCase

from library import storage
from library.film_episodes import episodes_for
from library.models import Asset, Edition, Paragraph, Revision, Rights, TimingMap, Unit
from library.services import canonical_bytes, digest, prepare_revision_validation, prepared_audio, validate_revision
from operations.management.commands.attach_audiovisual_film import measure_film, read_film_bundle
from operations import test_audiovisual_commands as base  # a module import, so its test classes do not run here too

NARRATION = {"job_id": "bicharak-narration-eleven-test", "takes_set_sha256": "b" * 64}
FILM_SECONDS = 320


def snapshot(revision):
    """Every row and stored byte a revision owns: rows, maps, evidence, rights, access policy and the private objects."""
    revision = Revision.objects.get(pk=revision.pk)
    fields = ("state", "version", "title", "description", "content_sha256", "anchor_revision", "access_policy",
              "download_policy", "validation_evidence", "preview", "published_at")
    assets = list(Asset.objects.filter(revision=revision).order_by("id").values())
    return {
        "revision": {f: getattr(revision, f) for f in fields},
        "units": list(Unit.objects.filter(revision=revision).order_by("ordinal").values()),
        "paragraphs": list(Paragraph.objects.filter(unit__revision=revision).order_by("unit__ordinal", "ordinal").values()),
        "assets": assets,
        "maps": list(TimingMap.objects.filter(revision=revision).order_by("id").values()),
        "rights": list(Rights.objects.filter(revision=revision).order_by("id").values()),
        "bytes": {a["storage_key"]: hashlib.sha256(storage._local_path(a["storage_key"]).read_bytes()).hexdigest()
                  for a in assets if a["storage_key"] and storage._local_path(a["storage_key"]).exists()},
    }


def translated_maps(revision):
    """Audio maps keyed by (unit ordinal, asset sha256, precision), anchors replaced by paragraph ordinals."""
    ordinals = {str(p.anchor_id): p.ordinal for p in Paragraph.objects.filter(unit__revision=revision)}
    out = {}
    for m in TimingMap.objects.filter(revision=revision, asset__kind="audio_chapter").select_related("asset__unit"):
        out[(m.asset.unit.ordinal, m.asset_sha256, m.precision)] = (
            m.measured, m.chapters, [{**s, "anchor_id": ordinals[s["anchor_id"]]} for s in m.segments])
    return out


class AddFilmFixture(TestCase):
    """Borrowed helpers (setUp, bicharak seed, audio/film/sample bundles and evidence) without re-running their tests."""
    A, B, F, P = base.AudiovisualCommandTests, base.AudiobookBundleTests, base.FilmCommandTests, base.AudiovisualPreviewCommandTests
    setUp, APPROVAL, complete_record = A.setUp, A.APPROVAL, staticmethod(A.complete_record)
    publish_stage, publish_bicharak, export, bundle = A.publish_stage, A.publish_bicharak, A.export, A.bundle
    evidence, attach, stage, browser, publish = A.evidence, A.attach, A.stage, A.browser, A.publish
    DURATION, audiobook_bundle = B.DURATION, B.audiobook_bundle
    film, stage_film, publish_film, film_evidence, timing_doc, REF = F.film, F.stage_film, F.publish_film, F.film_evidence, F.timing_doc, F.REF
    clip, stage_preview = P.clip, P.stage_preview
    del A, B, F, P

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls._media = tempfile.TemporaryDirectory(prefix="maison-add-film-")
        cls.FILM = Path(cls._media.name) / "film.mp4"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f"color=c=black:s=64x64:d={FILM_SECONDS}:r=1",
                        "-f", "lavfi", "-i", f"sine=frequency=440:duration={FILM_SECONDS}", "-c:v", "libx264", "-pix_fmt",
                        "yuv420p", "-g", "300", "-c:a", "aac", "-b:a", "16k", "-ac", "1", "-shortest", "-movflags", "+faststart",
                        str(cls.FILM)], check=True)
        cls.FILM_MS = measure_film(cls.FILM)["duration_ms"]
        cls.FILM_SHA = hashlib.sha256(cls.FILM.read_bytes()).hexdigest()

    @classmethod
    def tearDownClass(cls):
        cls._media.cleanup()
        super().tearDownClass()

    # --- live editions -----------------------------------------------------------------------------------
    def live_audio(self, narration=NARRATION, sample=False):
        """bicharak live with owner-cleared audiobook audio (paragraph and sentence maps, chapters), optionally a sample."""
        self.publish_bicharak()
        source = self.export()
        folder, audio_sha = self.audiobook_bundle(source, kbps=64)
        extra = {"narration": narration} if narration is not None else {}
        staged = self.stage(folder, self.evidence(source, audio_sha, tag="chapters", **extra))
        self.publish(self.browser(staged["content_sha256"], tag="chapters"))
        if sample:
            mp3, preview_json, sha = self.clip(audio_sha)
            staged = self.stage_preview(mp3, preview_json, self.evidence(source, audio_sha, tag="sample", preview_sha256=sha, **extra))
            self.publish(self.browser(staged["content_sha256"], checks={"audio_playback": True, "audio_preview": True}, tag="sample"))
        live = Edition.objects.get(slug="bicharak").live_revision
        return live, self.export(), audio_sha

    # --- the film bundle with an episode cue list ----------------------------------------------------------
    def episodes_doc(self, unit_id, **override):
        doc = {"schema": "earnalism.audiovisual-film-episodes.v1", "unit_id": unit_id, "mp4_sha256": self.FILM_SHA,
               "duration_ms": self.FILM_MS, "acts": [],
               "episodes": [{"n": 1, "act": None, "title": "as they were coming from school", "start_ms": 0, "end_ms": 150000,
                             "recap": None},
                            {"n": 2, "act": None, "title": "it was still winter", "start_ms": 150000, "end_ms": self.FILM_MS,
                             "recap": {"start_ms": 130000, "end_ms": 142000}}]}
        doc.update(override)
        return doc

    def episodic_bundle(self, unit_id, episodes="default", folder_name="episodic-bundle", cue="Hello", **override):
        folder = self.tmp / folder_name
        if folder.exists():
            shutil.rmtree(folder)
        folder.mkdir()
        shutil.copyfile(self.FILM, folder / "film.mp4")
        vtt = f"WEBVTT\n\n00:00.000 --> 00:05.000\n{cue}\n".encode()
        (folder / "film.vtt").write_bytes(vtt)
        row = {"unit_id": unit_id, "mp4": "film.mp4", "vtt": "film.vtt", "mp4_sha256": self.FILM_SHA,
               "vtt_sha256": hashlib.sha256(vtt).hexdigest(), "duration_ms": self.FILM_MS, "bytes": self.FILM.stat().st_size}
        if episodes is not None:
            raw = episodes if isinstance(episodes, bytes) else json.dumps(
                self.episodes_doc(unit_id) if episodes == "default" else episodes, ensure_ascii=False).encode()
            (folder / "film.episodes.json").write_bytes(raw)
            row.update({"episodes": "film.episodes.json", "episodes_sha256": hashlib.sha256(raw).hexdigest()})
        row.update(override)
        row = {k: v for k, v in row.items() if v is not None}
        (folder / "film.json").write_text(json.dumps({"schema": "earnalism.audiovisual-film-bundle.v1", "units": [row]}))
        return folder

    def add_film_evidence(self, source, tag="addfilm", narration=NARRATION, **override):
        extra = {"narration": narration} if narration is not None else {}
        return self.film_evidence(source, [self.FILM_SHA], tag=tag, **extra, **override)

    def add_film(self, folder, evidence, slug="bicharak"):
        return self.film("add-film", slug, "--publisher", str(self.publisher.public_id), "--bundle", str(folder),
                         "--evidence", evidence)

    def rollback_film(self, evidence, slug="bicharak"):
        return self.film("rollback-film", slug, "--publisher", str(self.publisher.public_id), "--evidence", evidence)

    def added(self, sample=False):
        live, source, audio_sha = self.live_audio(sample=sample)
        folder = self.episodic_bundle(source["units"][0]["unit_id"])
        evidence = self.add_film_evidence(source)
        before = snapshot(live)
        return live, source, audio_sha, folder, evidence, before, self.add_film(folder, evidence)

    def assert_nothing_written(self, live, before):
        self.assertEqual(Edition.objects.get(slug="bicharak").live_revision_id, live.id)
        self.assertFalse(Revision.objects.filter(edition=live.edition, state__in=["draft", "ready"]).exists())
        self.assertFalse(Asset.objects.filter(kind__in=["video", "video_captions"]).exists())
        self.assertEqual(list(Path(settings.MEDIA_ROOT).rglob("*.mp4")), [])  # nothing uploaded
        self.assertEqual(snapshot(live), before)


class AddFilmTests(AddFilmFixture):
    # --- the live revision is never written --------------------------------------------------------------
    def test_add_film_leaves_live_revision_byte_identical(self):
        live, _, _, _, _, before, staged = self.added()
        self.assertEqual(staged["status"], "staged")
        self.assertNotEqual(staged["revision_id"], str(live.id))
        self.assertEqual(snapshot(live), before)
        self.assertEqual(Edition.objects.get(slug="bicharak").live_revision_id, live.id)
        draft = Revision.objects.get(pk=staged["revision_id"])
        self.assertEqual(draft.state, "draft")
        self.assertNotIn("browser", draft.validation_evidence)

    def test_draft_audio_equals_live_audio(self):
        live, _, audio_sha, _, _, _, staged = self.added()
        draft = Revision.objects.get(pk=staged["revision_id"])
        live_audio = Asset.objects.get(revision=live, kind="audio_chapter")
        audio = Asset.objects.get(revision=draft, kind="audio_chapter")
        self.assertEqual((audio.sha256, audio.bytes, audio.duration_ms, audio.unit.ordinal),
                         (audio_sha, live_audio.bytes, live_audio.duration_ms, 1))
        self.assertNotEqual(audio.storage_key, live_audio.storage_key)
        self.assertEqual(hashlib.sha256(storage._local_path(audio.storage_key).read_bytes()).hexdigest(), audio_sha)
        # Every map (paragraph and sentence) is carried with its chapters, equal under the anchor translation.
        self.assertEqual(translated_maps(draft), translated_maps(live))
        self.assertEqual({k[2] for k in translated_maps(draft)}, {"paragraph", "sentence"})
        self.assertTrue(all(chapters for _, chapters, _ in translated_maps(draft).values()))
        self.assertTrue(all(m.text_sha256 == draft.content_sha256 for m in TimingMap.objects.filter(revision=draft)))
        evidence = draft.validation_evidence
        self.assertEqual(evidence["audiovisual_audio"], live.validation_evidence["audiovisual_audio"])
        self.assertIn(str(audio.id), evidence["offline_piece_manifests"])
        proof, live_proof = evidence["offline_piece_manifests"][str(audio.id)], live.validation_evidence["offline_piece_manifests"][str(live_audio.id)]
        self.assertEqual(proof["asset_sha256"], live_proof["asset_sha256"])  # fresh proof for the copied key, same bytes
        self.assertTrue(proof["storage_key"].startswith(f"revisions/{draft.id}/offline-pieces/{audio.id}-"))
        audio.revision = draft
        self.assertEqual({k: v for k, v in prepared_audio(audio).items() if k != "unit_id"},
                         {k: v for k, v in live.validation_evidence["media_assets"][str(live_audio.id)].items() if k != "unit_id"})
        self.assertEqual(draft.access_policy["audio"], live.access_policy["audio"])
        self.assertEqual(draft.access_policy["video"], "free")
        checks = {c["code"]: c["status"] for c in validate_revision(draft, prepared=prepare_revision_validation(draft.id))["checks"]}
        self.assertEqual({k for k, v in checks.items() if v == "fail"}, {"browser"}, checks)

    def test_rerun_reports_the_same_draft(self):
        _, _, _, folder, evidence, _, staged = self.added()
        counts = (Revision.objects.count(), Asset.objects.count(), TimingMap.objects.count())
        again = self.add_film(folder, evidence)
        self.assertEqual((again["status"], again["revision_id"], again["asset_sha256"]),
                         ("staged", staged["revision_id"], staged["asset_sha256"]))
        self.assertEqual((Revision.objects.count(), Asset.objects.count(), TimingMap.objects.count()), counts)

    def test_pre_offer_check_refuses_a_draft_whose_audio_differs_and_leaves_it(self):
        _, _, _, folder, evidence, _, staged = self.added()
        mapping = TimingMap.objects.get(revision_id=staged["revision_id"], precision="sentence")
        mapping.segments = [{**s, "end_ms": s["end_ms"] - 1} if i == 0 else s for i, s in enumerate(mapping.segments)]
        mapping.save()
        with self.assertRaisesMessage(CommandError, "differs from the live audio"):
            self.add_film(folder, evidence)
        self.assertEqual(Revision.objects.get(pk=staged["revision_id"]).state, "draft")

    def test_refuses_when_a_film_is_live_and_names_replace_step(self):
        live = self.publish_bicharak()
        source = self.export()
        folder = self.episodic_bundle(source["units"][0]["unit_id"])
        staged = self.stage_film(folder, self.film_evidence(source, [self.FILM_SHA], tag="first"))
        self.publish_film(self.browser(staged["content_sha256"], checks={"video_playback": True}, tag="first"))
        live = Edition.objects.get(slug="bicharak").live_revision
        before = snapshot(live)
        other = self.episodic_bundle(source["units"][0]["unit_id"], folder_name="other", cue="Another film")
        with self.assertRaisesMessage(CommandError, "replace step"):
            self.add_film(other, self.add_film_evidence(self.export()))
        # The film that is already live is reported, never staged again.
        self.assertEqual(self.add_film(folder, self.add_film_evidence(self.export(), tag="same"))["status"], "already_live")
        self.assertEqual(snapshot(live), before)
        self.assertFalse(Revision.objects.filter(edition=live.edition, state="draft").exists())

    def test_refuses_reader_only_live_revision(self):
        live = self.publish_bicharak()
        source = self.export()
        before = snapshot(live)
        with self.assertRaisesMessage(CommandError, "offers no owner-cleared audio"):
            self.add_film(self.episodic_bundle(source["units"][0]["unit_id"]), self.add_film_evidence(source))
        self.assert_nothing_written(live, before)

    def test_refuses_incomplete_live_audio_before_any_write(self):
        live, source, _ = self.live_audio()
        folder = self.episodic_bundle(source["units"][0]["unit_id"])
        evidence = self.add_film_evidence(source)
        chapter = Asset.objects.get(revision=live, kind="audio_chapter")
        key = str(chapter.id)

        def without_manifest(rev):
            rev.validation_evidence = {**rev.validation_evidence, "offline_piece_manifests": {}}
            rev.save()

        def unprepared(rev):
            media = dict(rev.validation_evidence["media_assets"])
            media[key] = {**media[key], "prepared": False}
            rev.validation_evidence = {**rev.validation_evidence, "media_assets": media}
            rev.save()

        def without_media(rev):
            media = {k: v for k, v in rev.validation_evidence["media_assets"].items() if k != key}
            rev.validation_evidence = {**rev.validation_evidence, "media_assets": media}
            rev.save()

        def unfrozen(change, table="maison_timing_map"):
            """A live revision and its children are frozen by database triggers; a damaged live revision is simulated
            by lifting them inside this subtest's transaction, which is rolled back afterwards."""
            def mutate(rev):
                with connection.cursor() as cursor:
                    cursor.execute("SET CONSTRAINTS ALL IMMEDIATE")
                    cursor.execute(f"ALTER TABLE {table} DISABLE TRIGGER USER")
                change(rev)
                with connection.cursor() as cursor:
                    cursor.execute("SET CONSTRAINTS ALL IMMEDIATE")
                    cursor.execute(f"ALTER TABLE {table} ENABLE TRIGGER USER")
            mutate.__name__ = change.__name__
            return mutate

        @unfrozen
        def without_paragraph_map(rev):
            TimingMap.objects.filter(revision=rev, precision="paragraph").delete()

        @unfrozen
        def sentence_map_on_other_text(rev):
            TimingMap.objects.filter(revision=rev, precision="sentence").update(text_sha256="c" * 64)

        @unfrozen
        def unmeasured_map(rev):
            TimingMap.objects.filter(revision=rev, precision="sentence").update(measured=False)

        def without_marker(rev):
            rev.validation_evidence = {k: v for k, v in rev.validation_evidence.items() if k != "audiovisual_audio"}
            rev.save()

        def clearance_without_audio(rev):
            clearance = dict(rev.validation_evidence["publication_clearance"])
            clearance["format_evidence"] = {k: v for k, v in clearance["format_evidence"].items() if k != "audio"}
            rev.validation_evidence = {**rev.validation_evidence, "publication_clearance": clearance}
            rev.save()

        def clearance_failing(rev):
            clearance = {**rev.validation_evidence["publication_clearance"], "status": "fail"}
            rev.validation_evidence = {**rev.validation_evidence, "publication_clearance": clearance}
            rev.save()

        def film_denied_but_video_offered(rev):
            Revision.objects.filter(pk=rev.pk).update(access_policy={**rev.access_policy, "video": "free"})
        film_denied_but_video_offered = unfrozen(film_denied_but_video_offered, "maison_edition_revision")

        cases = [(without_manifest, "offline piece manifest"), (unprepared, "prepared"), (without_media, "prepared"),
                 (without_paragraph_map, "paragraph timing map"), (sentence_map_on_other_text, "not bound"),
                 (unmeasured_map, "not bound"), (without_marker, "owner-cleared audio"),
                 (clearance_without_audio, "clearance does not cover audio"), (clearance_failing, "clearance"),
                 (film_denied_but_video_offered, "replace step")]
        for mutate, message in cases:
            with self.subTest(mutate.__name__), transaction.atomic():
                rev = Revision.objects.get(pk=live.pk)
                mutate(rev)
                before = snapshot(rev)
                with self.assertRaisesMessage(CommandError, message):
                    self.add_film(folder, evidence)
                self.assert_nothing_written(rev, before)
                transaction.set_rollback(True)

    def test_refuses_other_narration_digest(self):
        live, source, _ = self.live_audio()
        folder = self.episodic_bundle(source["units"][0]["unit_id"])
        before = snapshot(live)
        cases = [("other", {"job_id": NARRATION["job_id"], "takes_set_sha256": "d" * 64}, "different narration"),
                 ("otherjob", {"job_id": "other-job", "takes_set_sha256": NARRATION["takes_set_sha256"]}, "different narration"),
                 ("none", None, "narration"), ("malformed", {"job_id": "", "takes_set_sha256": "x"}, "narration")]
        for tag, narration, message in cases:
            with self.subTest(tag), self.assertRaisesMessage(CommandError, message):
                self.add_film(folder, self.add_film_evidence(source, tag=tag, narration=narration))
        self.assert_nothing_written(live, before)

    def test_refuses_when_live_audio_evidence_names_no_narration(self):
        live, source, _ = self.live_audio(narration=None)
        before = snapshot(live)
        with self.assertRaisesMessage(CommandError, "names no narration"):
            self.add_film(self.episodic_bundle(source["units"][0]["unit_id"]), self.add_film_evidence(source))
        self.assert_nothing_written(live, before)

    def test_refuses_episodes_with_wrong_mp4_sha_or_duration(self):
        live, source, _ = self.live_audio()
        unit = source["units"][0]["unit_id"]
        evidence = self.add_film_evidence(source)
        before = snapshot(live)
        cases = [("sha", self.episodes_doc(unit, mp4_sha256="e" * 64), "mp4_sha256"),
                 ("duration", self.episodes_doc(unit, duration_ms=self.FILM_MS + 1), "duration_ms"),
                 ("unit", self.episodes_doc("00000000-0000-4000-8000-000000000000"), "unit_id"),
                 ("rule", self.episodes_doc(unit, episodes=[
                     {"n": 1, "act": None, "title": "x", "start_ms": 0, "end_ms": 100000, "recap": None},
                     {"n": 2, "act": None, "title": "y", "start_ms": 100000, "end_ms": self.FILM_MS, "recap": None}]), "E-LENGTH")]
        for tag, doc, message in cases:
            with self.subTest(tag), self.assertRaisesMessage(CommandError, message):
                self.add_film(self.episodic_bundle(unit, episodes=doc), evidence)
        with self.subTest("hash"), self.assertRaisesMessage(CommandError, "episodes_sha256"):
            self.add_film(self.episodic_bundle(unit, episodes_sha256="f" * 64), evidence)
        with self.subTest("pair"), self.assertRaisesMessage(CommandError, "together"):
            self.add_film(self.episodic_bundle(unit, episodes_sha256=None), evidence)
        self.assert_nothing_written(live, before)

    def test_bundle_without_episodes_keeps_old_bundle_sha(self):
        self.publish_bicharak()
        unit = self.export()["units"][0]["unit_id"]
        plain = read_film_bundle(self.episodic_bundle(unit, episodes=None))
        mp4, vtt = plain["units"][0]["mp4"]["sha256"], plain["units"][0]["vtt"]["sha256"]
        old = digest(canonical_bytes({"film_json_sha256": hashlib.sha256((self.tmp / "episodic-bundle" / "film.json").read_bytes()).hexdigest(),
                                      "mp4": {unit: mp4}, "vtt": {unit: vtt}}))
        self.assertEqual(plain["bundle_sha256"], old)
        self.assertIsNone(plain["units"][0]["episodes"])
        episodic = read_film_bundle(self.episodic_bundle(unit))
        self.assertNotEqual(episodic["bundle_sha256"], old)
        self.assertEqual([e["n"] for e in episodic["units"][0]["episodes"]["parsed"]["episodes"]], [1, 2])

    def test_episodes_stored_in_media_assets_evidence(self):
        _, source, _, folder, _, _, staged = self.added()
        draft = Revision.objects.get(pk=staged["revision_id"])
        video = Asset.objects.get(revision=draft, kind="video")
        raw = (folder / "film.episodes.json").read_bytes()
        entry = draft.validation_evidence["media_assets"][str(video.id)]
        doc = self.episodes_doc(source["units"][0]["unit_id"])
        self.assertEqual((entry["episodes"], entry["acts"], entry["episodes_sha256"]),
                         (doc["episodes"], [], hashlib.sha256(raw).hexdigest()))
        self.assertEqual(entry["duration_ms"], video.duration_ms)
        video.revision = draft
        self.assertEqual(episodes_for(video), {"acts": [], "episodes": doc["episodes"]})

    def test_stage_stores_episodes_too(self):
        self.publish_bicharak()
        source = self.export()
        staged = self.stage_film(self.episodic_bundle(source["units"][0]["unit_id"]),
                                 self.film_evidence(source, [self.FILM_SHA], tag="stage"))
        video = Asset.objects.get(revision_id=staged["revision_id"], kind="video")
        self.assertEqual([e["n"] for e in episodes_for(video)["episodes"]], [1, 2])

    def test_clearance_format_evidence_carries_audio(self):
        live, _, _, _, evidence, _, staged = self.added()
        draft = Revision.objects.get(pk=staged["revision_id"])
        clearance = draft.validation_evidence["publication_clearance"]
        live_audio_ref = live.validation_evidence["publication_clearance"]["format_evidence"]["audio"]
        self.assertEqual(clearance["formats"], ["reader", "audio", "video"])
        self.assertEqual(clearance["format_evidence"]["audio"], live_audio_ref)
        self.assertTrue(clearance["format_evidence"]["video"].startswith(evidence + "#sha256="))
        self.assertTrue(clearance["format_evidence"]["reader"].startswith(evidence + "#sha256="))
        self.assertEqual(clearance["asset_sha256"], {str(a.id): a.sha256 for a in draft.assets.filter(state="ready")})
        self.assertTrue(draft.rights.filter(format="audio", action="read", approved=True, test_only=False).exists())
        self.assertTrue(draft.rights.filter(format="video", action="read", approved=True, test_only=False).exists())

    def test_publish_requires_audio_and_video_checks(self):
        live, _, _, _, _, before, staged = self.added()
        sha = staged["content_sha256"]
        for tag, checks, message in (("video", {"video_playback": True}, "audio playback"),
                                     ("audio", {"audio_playback": True}, "video playback")):
            with self.subTest(tag), self.assertRaisesMessage(CommandError, message):
                self.publish_film(self.browser(sha, checks=checks, tag=tag))
        self.assertEqual(Edition.objects.get(slug="bicharak").live_revision_id, live.id)
        result = self.publish_film(self.browser(sha, checks={"audio_playback": True, "video_playback": True}, tag="both"))
        current = Edition.objects.get(slug="bicharak").live_revision
        self.assertEqual((result["status"], str(current.id)), ("published", staged["revision_id"]))
        self.assertEqual(validate_revision(current, prepared=prepare_revision_validation(current.id))["status"], "pass")
        retired = Revision.objects.get(pk=live.id)
        self.assertEqual(retired.state, "retired")
        # Nothing of the old revision is deleted: rows, maps and private bytes stay.
        after = snapshot(retired)
        self.assertEqual((after["assets"], after["maps"], after["bytes"]), (before["assets"], before["maps"], before["bytes"]))

    def test_add_film_carries_the_live_sample_and_publish_needs_audio_preview(self):
        live, _, _, _, _, before, staged = self.added(sample=True)
        self.assertEqual(snapshot(live), before)
        draft = Revision.objects.get(pk=staged["revision_id"])
        sample = Asset.objects.get(revision=draft, kind="preview_audio")
        proof = draft.validation_evidence["audio_preview"]
        live_proof = live.validation_evidence["audio_preview"]
        self.assertEqual((proof["asset_id"], proof["unit_id"]), (str(sample.id), str(sample.unit_id)))
        self.assertEqual({k: v for k, v in proof.items() if k not in ("asset_id", "unit_id")},
                         {k: v for k, v in live_proof.items() if k not in ("asset_id", "unit_id")})
        self.assertTrue(draft.rights.filter(format="audio", action="preview", approved=True, test_only=False).exists())
        checks = {c["code"]: c["status"] for c in validate_revision(draft, prepared=prepare_revision_validation(draft.id))["checks"]}
        self.assertEqual({k for k, v in checks.items() if v == "fail"}, {"browser"}, checks)
        with self.assertRaisesMessage(CommandError, "audio_preview"):
            self.publish_film(self.browser(staged["content_sha256"], checks={"audio_playback": True, "video_playback": True}, tag="nosample"))
        result = self.publish_film(self.browser(staged["content_sha256"], tag="all",
                                                checks={"audio_playback": True, "video_playback": True, "audio_preview": True}))
        self.assertEqual(result["status"], "published")

    def test_stage_preview_carries_every_map_with_chapters(self):
        live, source, audio_sha = self.live_audio()
        mp3, preview_json, sha = self.clip(audio_sha)
        staged = self.stage_preview(mp3, preview_json, self.evidence(source, audio_sha, tag="sample", preview_sha256=sha))
        draft = Revision.objects.get(pk=staged["revision_id"])
        self.assertEqual(translated_maps(draft), translated_maps(live))
        self.assertEqual({k[2] for k in translated_maps(draft)}, {"paragraph", "sentence"})
        self.assertTrue(all(chapters for _, chapters, _ in translated_maps(draft).values()))


    # --- records nobody approved (owner instruction of 23 December 2026) ---------------------------------
    def test_clearance_names_the_formats_nobody_approved(self):
        pending = {"status": "DRAFT_PENDING_OWNER_APPROVAL", "owner_approval": None}
        live, source, _ = self.live_audio()
        folder = self.episodic_bundle(source["units"][0]["unit_id"])
        staged = self.add_film(folder, self.add_film_evidence(source, **pending))
        clearance = Revision.objects.get(pk=staged["revision_id"]).validation_evidence["publication_clearance"]
        self.assertEqual(clearance["no_person_approval"], ["reader", "video"])  # the audio record was approved
        self.assertEqual(clearance["basis"], "automatic_checks_no_person_approval_owner_instruction_2026-12-23_video")

    def test_add_film_keeps_saying_that_nobody_approved_the_carried_audio(self):
        pending = {"status": "DRAFT_PENDING_OWNER_APPROVAL", "owner_approval": None}
        self.publish_bicharak()
        source = self.export()
        folder, audio_sha = self.audiobook_bundle(source, kbps=64)
        staged = self.stage(folder, self.evidence(source, audio_sha, tag="chapters", narration=NARRATION, **pending))
        self.publish(self.browser(staged["content_sha256"], tag="chapters"))
        source = self.export()
        added = self.add_film(self.episodic_bundle(source["units"][0]["unit_id"]), self.add_film_evidence(source))
        clearance = Revision.objects.get(pk=added["revision_id"]).validation_evidence["publication_clearance"]
        self.assertEqual(clearance["no_person_approval"], ["audio"])
        self.assertEqual(clearance["basis"], "owner_authorized_public_domain_term_evidence_video")


class RollbackFilmTests(AddFilmFixture):
    """rollback-film: a reader-and-audio revision built from the live film revision; nothing is deleted."""

    def live_film(self, sample=False):
        live, source, audio_sha, folder, evidence, before, staged = self.added(sample=sample)
        checks = {"audio_playback": True, "video_playback": True, **({"audio_preview": True} if sample else {})}
        self.publish_film(self.browser(staged["content_sha256"], checks=checks, tag="filmlive"))
        return Edition.objects.get(slug="bicharak").live_revision, audio_sha, folder

    def rollback_evidence(self, audio_sha, tag="rollback", **override):
        return self.evidence(self.export(), audio_sha, tag=tag, **{"narration": NARRATION, **override})

    def test_rollback_draft_has_no_film_and_same_audio(self):
        live, audio_sha, _ = self.live_film()
        before = snapshot(live)
        staged = self.rollback_film(self.rollback_evidence(audio_sha))
        self.assertEqual(snapshot(live), before)
        draft = Revision.objects.get(pk=staged["revision_id"])
        self.assertEqual(draft.state, "draft")
        self.assertFalse(draft.assets.filter(kind__in=["video", "video_captions"]).exists())
        self.assertFalse(TimingMap.objects.filter(revision=draft, asset__kind="video").exists())
        self.assertEqual(draft.access_policy["video"], "deny")
        self.assertEqual(draft.access_policy["audio"], live.access_policy["audio"])
        self.assertEqual(translated_maps(draft), translated_maps(live))
        self.assertEqual(Asset.objects.get(revision=draft, kind="audio_chapter").sha256, audio_sha)
        clearance = draft.validation_evidence["publication_clearance"]
        self.assertEqual((clearance["formats"], sorted(clearance["format_evidence"])), (["reader", "audio"], ["audio", "reader"]))
        self.assertFalse(draft.rights.filter(format="video", approved=True).exists())
        self.assertEqual(staged["browser_checks_required"], ["audio_playback"])
        checks = {c["code"]: c["status"] for c in validate_revision(draft, prepared=prepare_revision_validation(draft.id))["checks"]}
        self.assertEqual({k for k, v in checks.items() if v == "fail"}, {"browser"}, checks)
        # Publish needs audio playback; then the film revision is retired, never deleted, and its private bytes stay.
        with self.assertRaisesMessage(CommandError, "audio playback"):
            self.publish_film(self.browser(draft.content_sha256, checks={"video_playback": True}, tag="rbvideo"))
        result = self.publish_film(self.browser(draft.content_sha256, checks={"audio_playback": True}, tag="rb"))
        self.assertEqual((result["status"], str(Edition.objects.get(slug="bicharak").live_revision_id)), ("published", str(draft.id)))
        retired = snapshot(live)
        self.assertEqual(retired["revision"]["state"], "retired")
        self.assertEqual((retired["assets"], retired["maps"], retired["bytes"]), (before["assets"], before["maps"], before["bytes"]))
        self.assertTrue(any(a["kind"] == "video" for a in retired["assets"]))

    def test_rollback_rerun_reports_the_same_draft(self):
        _, audio_sha, _ = self.live_film()
        evidence = self.rollback_evidence(audio_sha)
        staged = self.rollback_film(evidence)
        counts = (Revision.objects.count(), Asset.objects.count(), TimingMap.objects.count())
        again = self.rollback_film(evidence)
        self.assertEqual((again["revision_id"], again["asset_sha256"]), (staged["revision_id"], staged["asset_sha256"]))
        self.assertEqual((Revision.objects.count(), Asset.objects.count(), TimingMap.objects.count()), counts)

    def test_rollback_carries_the_sample(self):
        live, audio_sha, _ = self.live_film(sample=True)
        staged = self.rollback_film(self.rollback_evidence(audio_sha))
        self.assertEqual(staged["browser_checks_required"], ["audio_playback", "audio_preview"])
        draft = Revision.objects.get(pk=staged["revision_id"])
        self.assertEqual(Asset.objects.get(revision=draft, kind="preview_audio").sha256,
                         Asset.objects.get(revision=live, kind="preview_audio").sha256)
        with self.assertRaisesMessage(CommandError, "audio_preview"):
            self.publish_film(self.browser(draft.content_sha256, checks={"audio_playback": True}, tag="nosample"))

    def test_rollback_refuses_without_live_film(self):
        live, _, audio_sha = self.live_audio()
        before = snapshot(live)
        with self.assertRaisesMessage(CommandError, "carries no film"):
            self.rollback_film(self.rollback_evidence(audio_sha))
        self.assertEqual(snapshot(live), before)
        self.assertFalse(Revision.objects.filter(edition=live.edition, state="draft").exists())

    def test_rollback_refuses_evidence_that_does_not_clear_the_live_audio(self):
        live, audio_sha, _ = self.live_film()
        before = snapshot(live)
        cases = [("formats", {"formats": ["reader", "video"]}, "formats"), ("audio", {"audio_sha256": ["0" * 64]}, "audio_sha256"),
                 ("narration", {"narration": {"job_id": "other", "takes_set_sha256": "d" * 64}}, "different narration"),
                 ("draft", {"status": "DRAFT_NOT_APPROVED"}, "draft")]
        for tag, override, message in cases:
            with self.subTest(tag), self.assertRaisesMessage(CommandError, message):
                self.rollback_film(self.rollback_evidence(audio_sha, tag=tag, **override))
        self.assertEqual(snapshot(live), before)
        self.assertFalse(Revision.objects.filter(edition=live.edition, state="draft").exists())

    def test_rollback_then_add_film_again_with_same_bundle(self):
        _, audio_sha, folder = self.live_film()
        film_sha = Asset.objects.get(revision=Edition.objects.get(slug="bicharak").live_revision, kind="video").sha256
        staged = self.rollback_film(self.rollback_evidence(audio_sha))
        self.publish_film(self.browser(staged["content_sha256"], checks={"audio_playback": True}, tag="rb"))
        rolled = Edition.objects.get(slug="bicharak").live_revision
        self.assertFalse(rolled.assets.filter(kind="video").exists())
        before = snapshot(rolled)
        # "The same bundle": the same film, captions and cue list bytes. film.json and the cue list name the unit id, and
        # every clone gets new unit ids, so eav bundle-film re-binds them to the current export (a film.json that names
        # the retired revision's unit is refused, as for stage).
        with self.assertRaisesMessage(CommandError, "is not a unit of the live revision"):
            self.add_film(folder, self.add_film_evidence(self.export(), tag="stale"))
        source = self.export()
        rebound = self.episodic_bundle(source["units"][0]["unit_id"], folder_name="rebound")
        self.assertEqual([(rebound / n).read_bytes() for n in ("film.mp4", "film.vtt")],
                         [(folder / n).read_bytes() for n in ("film.mp4", "film.vtt")])
        again = self.add_film(rebound, self.add_film_evidence(source, tag="again"))
        self.assertEqual(snapshot(rolled), before)
        result = self.publish_film(self.browser(again["content_sha256"], checks={"audio_playback": True, "video_playback": True},
                                                tag="again"))
        live = Edition.objects.get(slug="bicharak").live_revision
        self.assertEqual((result["status"], str(live.id)), ("published", again["revision_id"]))
        self.assertEqual(Asset.objects.get(revision=live, kind="video").sha256, film_sha)
        self.assertEqual(Asset.objects.get(revision=live, kind="audio_chapter").sha256, audio_sha)
        self.assertEqual(translated_maps(live), translated_maps(rolled))
        self.assertEqual(validate_revision(live, prepared=prepare_revision_validation(live.id))["status"], "pass")
