"""Audiovisual source export and owner-cleared audio attachment keep every publication gate."""
import hashlib
import io
import json
import shutil
import subprocess
import tempfile
from pathlib import Path

from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import TestCase, override_settings
from operations.management.commands.attach_audiovisual_audio import Command, check_approved, read_bundle

from core.models import AuditEvent
from library.sentences import split_sentences
from library.models import Asset, Edition, Paragraph, Revision, TimingMap
from library.services import prepare_revision_validation, revision_hash, validate_revision

EVIDENCE_DIR = Path(settings.BASE_DIR) / "docs" / "evidence"


class AudiovisualFixture(TestCase):
    """Shared seed: the real cleared bicharak edition, an audio bundle and synthetic evidence."""

    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.tmp = Path(directory.name)
        (self.tmp / "media").mkdir()
        options = override_settings(MEDIA_ROOT=str(self.tmp / "media"), LOCAL=True)
        options.enable(); self.addCleanup(options.disable)
        self.publisher = get_user_model().objects.create_user("publisher@example.test", "Test-Only-Passphrase-47", is_verified=True)
        self.publisher.is_staff = True
        self.publisher.save()
        self.publisher.user_permissions.add(Permission.objects.get(codename="publish_revision"))

    # --- seed: the real cleared bicharak edition, published through the existing command ---------
    def publish_stage(self, stage, *extra):
        out = io.StringIO()
        call_command("publish_cleared_editions", stage, "--publisher", str(self.publisher.public_id), "--book", "bicharak",
                     *extra, stdout=out)
        return json.loads(out.getvalue().split("MAISON_OUT ", 1)[1])["bicharak"]

    def publish_bicharak(self):
        imported = self.publish_stage("import")
        report = self.tmp / "browser.json"
        report.write_text(json.dumps({"scope": "test_replica", "books": {"bicharak": {"status": "pass", "sha256": imported["sha256"]}}}))
        self.publish_stage("evidence", "--browser-report", str(report))
        self.publish_stage("publish")
        return Edition.objects.get(slug="bicharak").live_revision

    def export(self):
        out = self.tmp / "source.json"
        call_command("export_audiovisual_source", "bicharak", "--out", str(out), stdout=io.StringIO())
        return json.loads(out.read_text())

    def bundle(self, source, extra_files=()):
        folder = self.tmp / "bundle"
        if folder.exists():
            shutil.rmtree(folder)
        folder.mkdir()
        mp3 = folder / "unit-01.mp3"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "sine=frequency=440:duration=2", "-ac", "1",
                        "-ar", "44100", "-c:a", "libmp3lame", "-b:a", "96k", str(mp3)], check=True)
        unit = source["units"][0]
        count = len(unit["paragraphs"])
        step = 2000 // count
        segments = [{"anchor_id": p["anchor_id"], "start_offset_chars": 0, "end_offset_chars": len(p["text"]),
                     "start_ms": i * step, "end_ms": (i + 1) * step} for i, p in enumerate(unit["paragraphs"])]
        (folder / "timing.json").write_text(json.dumps({"units": [{"unit_id": unit["unit_id"], "mp3": mp3.name, "segments": segments}]}))
        for name in extra_files:
            (folder / name).write_bytes(b"\x00\x00\x00\x18ftypmp42 synthetic test video")
        return folder, hashlib.sha256(mp3.read_bytes()).hexdigest()

    APPROVAL = {"by": "owner (synthetic test only)", "at": "2026-11-23T10:00:00+05:30"}

    def evidence(self, source, audio_sha, tag="ok", **override):
        name = f"audiovisual-clearance-test-only-{self.id().rsplit('.', 1)[-1]}-{tag}.json"
        path = EVIDENCE_DIR / name
        doc = {"schema": "earnalism.audiovisual-clearance-evidence.v1", "edition_slug": "bicharak",
            "source_content_sha256": source["content_sha256"], "territories": list(settings.MAISON_PUBLICATION_TERRITORIES),
            "formats": ["reader", "audio"], "audio_sha256": [audio_sha], "basis": "synthetic isolated test only",
            "status": "OWNER_APPROVED", "owner_approval": dict(self.APPROVAL), **self.complete_record()}
        doc.update(override)
        path.write_text(json.dumps(doc))
        self.addCleanup(path.unlink, missing_ok=True)
        return "docs/evidence/" + name

    @staticmethod
    def complete_record():
        """The per-title fields the owner completes (spec owner answer 4); synthetic test values."""
        return {"term_per_territory": {t: "synthetic test only: public domain" for t in settings.MAISON_PUBLICATION_TERRITORIES},
                "text_source_licence": "synthetic test only", "cover_provenance": "synthetic test only",
                "dry_narration": False,
                "music": {"route": "vcsl", "licence": "CC0-1.0", "source_and_licence": "synthetic test only: VCSL CC0"}}

    def attach(self, *args):
        out = io.StringIO()
        call_command("attach_audiovisual_audio", *args, stdout=out)
        return json.loads(out.getvalue().split("MAISON_OUT ", 1)[1])

    def stage(self, folder, evidence):
        return self.attach("stage", "bicharak", "--publisher", str(self.publisher.public_id),
                           "--bundle", str(folder), "--evidence", evidence)

    def browser(self, sha, checks=None, status="pass", tag="ok"):
        name = f"audiovisual-browser-test-only-{self.id().rsplit('.', 1)[-1]}-{tag}.json"
        path = EVIDENCE_DIR / name
        path.write_text(json.dumps({"sha256": sha, "status": status, "scope": "test_replica",
                                    "checks": {"audio_playback": True} if checks is None else checks}))
        self.addCleanup(path.unlink, missing_ok=True)
        return "docs/evidence/" + name

    def publish(self, report):
        return self.attach("publish", "bicharak", "--publisher", str(self.publisher.public_id), "--browser-report", report)

    def staged(self):
        old = self.publish_bicharak()
        source = self.export()
        folder, audio_sha = self.bundle(source)
        evidence = self.evidence(source, audio_sha)
        return old, folder, audio_sha, evidence, self.stage(folder, evidence)


class AudiovisualCommandTests(AudiovisualFixture):
    # --- export -----------------------------------------------------------------------------------
    def test_export_refuses_without_live_revision(self):
        self.publish_stage("import")
        with self.assertRaisesMessage(CommandError, "no live revision"):
            self.export()

    def test_export_shape_and_hash(self):
        live = self.publish_bicharak()
        source = self.export()
        self.assertEqual(source["content_sha256"], revision_hash(live))
        self.assertEqual((source["edition_id"], source["revision_id"]), (str(live.edition_id), str(live.id)))
        self.assertEqual(source["language"], "bn")
        self.assertTrue(source["public_domain_evidence"])
        self.assertEqual(source["rights"], {"reader": ["preview", "read"]})
        unit = live.units.get()
        self.assertEqual([u["unit_id"] for u in source["units"]], [str(unit.id)])
        self.assertEqual(source["units"][0]["title"], unit.title)
        self.assertEqual(source["units"][0]["paragraphs"],
                         [{"anchor_id": str(p.anchor_id), "kind": p.kind, "text": p.text} for p in unit.paragraphs.order_by("ordinal")])

    def test_export_revision_round_trips_staged_draft_ids(self):
        _, _, audio_sha, _, staged = self.staged()
        draft = Revision.objects.get(pk=staged["revision_id"])
        out = self.tmp / "draft.json"
        call_command("export_audiovisual_source", "bicharak", "--revision", str(draft.id), "--out", str(out), stdout=io.StringIO())
        source = json.loads(out.read_text())
        self.assertEqual((source["revision_id"], source["state"], source["content_sha256"]), (str(draft.id), "draft", draft.content_sha256))
        unit = draft.units.get()
        self.assertEqual(source["units"][0]["unit_id"], str(unit.id))
        self.assertEqual([p["anchor_id"] for p in source["units"][0]["paragraphs"]],
                         [str(p.anchor_id) for p in unit.paragraphs.order_by("ordinal")])
        asset = draft.assets.get(kind="audio_chapter")
        self.assertIn({"asset_id": str(asset.id), "kind": "audio_chapter", "unit_id": str(unit.id), "sha256": audio_sha,
                       "bytes": asset.bytes, "content_type": "audio/mpeg", "duration_ms": asset.duration_ms}, source["assets"])
        mapping = TimingMap.objects.get(asset=asset)
        self.assertEqual(source["timing_maps"], [{"map_id": str(mapping.id), "asset_id": str(asset.id), "asset_sha256": audio_sha,
            "text_sha256": draft.content_sha256, "precision": "paragraph", "segments": mapping.segments}])
        self.assertEqual(source["rights"], {"audio": ["read"], "reader": ["preview", "read"]})

    # --- attach: stage ------------------------------------------------------------------------------
    def test_stage_leaves_a_cleared_draft_and_does_not_publish(self):
        old, _, audio_sha, _, staged = self.staged()
        self.assertEqual(staged["status"], "staged")
        self.assertEqual(Edition.objects.get(slug="bicharak").live_revision_id, old.id)
        draft = Revision.objects.get(pk=staged["revision_id"])
        self.assertEqual((draft.state, staged["content_sha256"]), ("draft", draft.content_sha256))
        self.assertNotIn("browser", draft.validation_evidence)
        self.assertEqual(staged["asset_sha256"], {str(a.id): a.sha256 for a in draft.assets.filter(state="ready")})
        self.assertEqual(draft.access_policy["audio"], "free")
        asset = Asset.objects.get(revision=draft, kind="audio_chapter")
        self.assertEqual((asset.sha256, asset.provider, asset.state, asset.unit.ordinal), (audio_sha, "r2", "ready", 1))
        mapping = TimingMap.objects.get(revision=draft, asset=asset)
        self.assertEqual((mapping.text_sha256, mapping.asset_sha256, mapping.measured), (draft.content_sha256, audio_sha, True))
        clearance = draft.validation_evidence["publication_clearance"]
        self.assertEqual((clearance["formats"], clearance["asset_sha256"]), (["reader", "audio"], staged["asset_sha256"]))
        checks = {c["code"]: c["status"] for c in validate_revision(draft, prepared=prepare_revision_validation(draft.id))["checks"]}
        self.assertEqual({k for k, v in checks.items() if v == "fail"}, {"browser"})
        self.assertTrue(AuditEvent.objects.filter(actor=self.publisher, action="asset.complete", entity_id=str(asset.id),
                                                  detail__channel="server_job").exists())

    CREDIT = {"license": "CC-BY-SA-4.0", "license_url": "https://creativecommons.org/licenses/by-sa/4.0/",
              "attribution": "Synthetic story by a synthetic author; Bengali Wikisource transcription and its contributors.",
              "contributors_url": "https://bn.wikisource.org/w/index.php?title=Synthetic&action=history", "scope": "transcription only"}

    def staged_with_credit(self, credit):
        self.publish_bicharak()
        source = self.export()
        folder, audio_sha = self.bundle(source)
        evidence = self.evidence(source, audio_sha, text_source_licence=credit)
        return folder, evidence, self.stage(folder, evidence)

    def test_stage_keeps_the_text_source_credit_on_the_draft_and_is_idempotent(self):
        folder, evidence, staged = self.staged_with_credit(self.CREDIT)
        draft = Revision.objects.get(pk=staged["revision_id"])
        self.assertEqual(draft.validation_evidence["text_source"], self.CREDIT)
        version = draft.version
        again = self.stage(folder, evidence)
        draft.refresh_from_db()
        self.assertEqual((again["revision_id"], draft.version), (staged["revision_id"], version))
        self.assertEqual(draft.validation_evidence["text_source"], self.CREDIT)

    def test_stage_adds_no_text_source_for_a_record_without_a_filled_credit_object(self):
        _, _, _, _, staged = self.staged()   # the synthetic record's text_source_licence is a plain string
        draft = Revision.objects.get(pk=staged["revision_id"])
        self.assertNotIn("text_source", draft.validation_evidence)

    def test_stage_rerun_is_idempotent(self):
        _, folder, _, evidence, staged = self.staged()
        revisions, assets, maps = Revision.objects.count(), Asset.objects.count(), TimingMap.objects.count()
        again = self.stage(folder, evidence)
        self.assertEqual((again["status"], again["revision_id"], again["content_sha256"], again["asset_sha256"]),
                         ("staged", staged["revision_id"], staged["content_sha256"], staged["asset_sha256"]))
        self.assertEqual((Revision.objects.count(), Asset.objects.count(), TimingMap.objects.count()), (revisions, assets, maps))

    # --- attach: publish ----------------------------------------------------------------------------
    def assert_unchanged(self, old, staged):
        draft = Revision.objects.get(pk=staged["revision_id"])
        self.assertEqual(draft.state, "draft")
        self.assertNotIn("browser", draft.validation_evidence)
        self.assertEqual(Edition.objects.get(slug="bicharak").live_revision_id, old.id)

    def test_publish_refuses_report_for_another_hash(self):
        old, _, _, _, staged = self.staged()
        with self.assertRaisesMessage(CommandError, "browser report"):
            self.publish(self.browser(old.content_sha256))
        with self.assertRaisesMessage(CommandError, "browser report"):
            self.publish(self.browser(staged["content_sha256"], status="fail", tag="fail"))
        self.assert_unchanged(old, staged)

    def test_publish_refuses_report_without_audio_scope(self):
        old, _, _, _, staged = self.staged()
        with self.assertRaisesMessage(CommandError, "audio"):
            self.publish(self.browser(staged["content_sha256"], checks={"reader": True}))
        with self.assertRaisesMessage(CommandError, "browser report"):
            self.publish("docs/evidence/audiovisual-browser-missing-test-only.json")
        self.assert_unchanged(old, staged)

    def test_publish_with_matching_report_goes_live_with_audio(self):
        old, folder, audio_sha, evidence, staged = self.staged()
        result = self.publish(self.browser(staged["content_sha256"]))
        live = Edition.objects.get(slug="bicharak").live_revision
        self.assertEqual((result["status"], result["revision_id"], str(live.id), live.state), ("published", staged["revision_id"], staged["revision_id"], "live"))
        self.assertEqual(Revision.objects.get(pk=old.id).state, "retired")
        self.assertEqual(live.validation_evidence["browser"]["checks"], {"audio_playback": True})
        self.assertEqual(Asset.objects.get(revision=live, kind="audio_chapter").sha256, audio_sha)
        report = validate_revision(live, prepared=prepare_revision_validation(live.id))
        checks = {c["code"]: c["status"] for c in report["checks"]}
        self.assertEqual(report["status"], "pass", checks)
        self.assertEqual((checks["timing_map"], checks["publication_regions"], checks["publication_clearance"], checks["browser"]),
                         ("pass", "pass", "pass", "pass"))
        self.assertEqual(set(live.rights.filter(format="audio", approved=True, test_only=False).values_list("action", flat=True)), {"read"})
        self.assertTrue(AuditEvent.objects.filter(actor=self.publisher, action="revision.publish", entity_id=str(live.id),
                                                  detail__channel="server_job").exists())
        # Reruns report the live audio and create nothing new.
        revisions, assets = Revision.objects.count(), Asset.objects.count()
        self.assertEqual(self.stage(folder, evidence)["status"], "already_live")
        self.assertEqual(self.publish(self.browser(staged["content_sha256"], tag="again"))["status"], "already_live")
        self.assertEqual((Revision.objects.count(), Asset.objects.count()), (revisions, assets))

    def test_attach_refuses_video_files(self):
        live = self.publish_bicharak()
        source = self.export()
        folder, audio_sha = self.bundle(source, extra_files=("film.mp4",))
        with self.assertRaisesMessage(CommandError, "Stream hosting held"):
            self.stage(folder, self.evidence(source, audio_sha))
        self.assertEqual(Edition.objects.get(slug="bicharak").live_revision_id, live.id)
        self.assertEqual(Revision.objects.filter(edition=live.edition).count(), 1)

    def test_attach_refuses_incomplete_timing_before_any_mutation(self):
        live = self.publish_bicharak()
        source = self.export()
        folder, audio_sha = self.bundle(source)
        timing = json.loads((folder / "timing.json").read_text())
        timing["units"][0]["segments"].pop()
        (folder / "timing.json").write_text(json.dumps(timing))
        with self.assertRaisesMessage(CommandError, "timing.json unit 1"):
            self.stage(folder, self.evidence(source, audio_sha))
        self.assertEqual(Revision.objects.filter(edition=live.edition).count(), 1)

    def test_attach_refuses_evidence_without_owner_approval(self):
        """R12: owner approval is enforced in code; a draft or unapproved record changes nothing."""
        live = self.publish_bicharak()
        source = self.export()
        folder, audio_sha = self.bundle(source)
        cases = [("draft", {"status": "DRAFT_NOT_APPROVED: complete it"}, "draft"),
                 ("null", {"owner_approval": None}, "owner_approval"),
                 ("missing", {"owner_approval": "yes"}, "owner_approval"),
                 ("nowho", {"owner_approval": {"at": "2026-11-23T10:00:00+05:30"}}, "owner_approval"),
                 ("nowhen", {"owner_approval": {"by": "owner"}}, "owner_approval"),
                 ("blank", {"owner_approval": {"by": " ", "at": ""}}, "owner_approval")]
        for tag, override, message in cases:
            with self.subTest(tag), self.assertRaisesMessage(CommandError, message):
                self.stage(folder, self.evidence(source, audio_sha, tag=tag, **override))
        unapproved = self.evidence(source, audio_sha, tag="dropped")
        path = EVIDENCE_DIR / unapproved.rsplit("/", 1)[1]
        doc = json.loads(path.read_text())
        del doc["owner_approval"]
        path.write_text(json.dumps(doc))
        with self.assertRaisesMessage(CommandError, "owner_approval"):
            self.stage(folder, unapproved)
        self.assertEqual(Edition.objects.get(slug="bicharak").live_revision_id, live.id)
        self.assertEqual(Revision.objects.filter(edition=live.edition).count(), 1)

    def test_attach_refuses_incomplete_clearance_record(self):
        """R24: term per territory, text-source licence, cover provenance and music licence are all required."""
        live = self.publish_bicharak()
        source = self.export()
        folder, audio_sha = self.bundle(source)
        first = list(settings.MAISON_PUBLICATION_TERRITORIES)[0]
        partial_terms = {t: "public domain" for t in list(settings.MAISON_PUBLICATION_TERRITORIES)[1:]}
        cases = [("noterms", {"term_per_territory": {}}, "term_per_territory"),
                 ("oneterm", {"term_per_territory": partial_terms}, first),
                 ("blankterm", {"term_per_territory": {**partial_terms, first: " "}}, first),
                 ("termlist", {"term_per_territory": ["public domain"]}, "term_per_territory"),
                 ("notext", {"text_source_licence": None}, "text_source_licence"),
                 ("blanktext", {"text_source_licence": ""}, "text_source_licence"),
                 ("nocover", {"cover_provenance": None}, "cover_provenance"),
                 ("nomusic", {"music": None}, "music"),
                 ("nomusiclicence", {"music": {"route": "vcsl", "licence": "CC0-1.0", "source_and_licence": None}}, "music"),
                 ("noroute", {"music": {"licence": "CC0-1.0", "source_and_licence": "VCSL"}}, "music"),
                 ("nodryflag", {"dry_narration": None, "music": None}, "music")]
        for tag, override, message in cases:
            with self.subTest(tag), self.assertRaisesMessage(CommandError, message):
                self.stage(folder, self.evidence(source, audio_sha, tag=tag, **override))
        self.assertEqual(Edition.objects.get(slug="bicharak").live_revision_id, live.id)
        self.assertEqual(Revision.objects.filter(edition=live.edition).count(), 1)

    def test_attach_accepts_dry_narration_without_music(self):
        old = self.publish_bicharak()
        source = self.export()
        folder, audio_sha = self.bundle(source)
        staged = self.stage(folder, self.evidence(source, audio_sha, tag="dry", dry_narration=True, music=None))
        self.assertEqual(staged["status"], "staged")
        self.assertNotEqual(staged["revision_id"], str(old.id))

    def with_provenance(self, folder, score_sha):
        """Add eav's per-unit provenance to timing.json (score_sha None = narration only)."""
        timing = json.loads((folder / "timing.json").read_text())
        unit_id = timing["units"][0]["unit_id"]
        timing["provenance"] = {"method": "eav.film.narration_track", "units": {unit_id: {
            "mastered_with": "eav.mix.duck_and_master" if score_sha else "eav.mix.master",
            "score_sha256": score_sha}}}
        (folder / "timing.json").write_text(json.dumps(timing))

    def test_attach_refuses_dry_claim_when_the_bundle_mixed_a_score(self):
        """R27 (minor 2): dry_narration true must match the bundle's per-unit score provenance."""
        live = self.publish_bicharak()
        source = self.export()
        folder, audio_sha = self.bundle(source)
        self.with_provenance(folder, "b" * 64)
        with self.assertRaisesMessage(CommandError, "dry_narration"):
            self.stage(folder, self.evidence(source, audio_sha, tag="drymixed", dry_narration=True, music=None))
        self.assertEqual(Revision.objects.filter(edition=live.edition).count(), 1)
        self.with_provenance(folder, None)
        staged = self.stage(folder, self.evidence(source, audio_sha, tag="dryok", dry_narration=True, music=None))
        self.assertEqual(staged["status"], "staged")

    def test_attach_refuses_without_evidence_file(self):
        live = self.publish_bicharak()
        source = self.export()
        folder, _ = self.bundle(source)
        with self.assertRaisesMessage(CommandError, "evidence"):
            self.stage(folder, "docs/evidence/audiovisual-clearance-missing-test-only.json")
        self.assertEqual(Edition.objects.get(slug="bicharak").live_revision_id, live.id)
        self.assertEqual(Revision.objects.filter(edition=live.edition).count(), 1)


# A drafted record nobody approved (owner instruction of 23 December 2026: it publishes on the automatic checks alone).
PENDING = {"status": "DRAFT_PENDING_OWNER_APPROVAL", "owner_approval": None}
NO_PERSON = "automatic_checks_no_person_approval_owner_instruction_2026-12-23"
NO_PERSON_NOTE = "automatic checks only; no person approved this record (owner instruction of 23 December 2026)"


def rights_notes(revision, fmt):
    return [json.loads(r.evidence) for r in revision.rights.filter(format=fmt, approved=True, test_only=False)]


class PendingAudioRecordTests(AudiovisualFixture):
    """A record with status exactly DRAFT_PENDING_OWNER_APPROVAL and owner_approval null needs no approval; every other
    check is unchanged, and the publication evidence says that no person approved it."""

    def pending(self, tag="pending", **override):
        self.live = self.publish_bicharak()
        source = self.export()
        folder, audio_sha = self.bundle(source)
        self.with_score(folder, None)
        return source, folder, audio_sha, self.evidence(source, audio_sha, tag=tag,
                                                        **{**PENDING, "dry_narration": True, "music": None, **override})

    def with_score(self, folder, score_sha):
        timing = json.loads((folder / "timing.json").read_text())
        timing["provenance"] = {"method": "eav.film.narration_track", "units": {timing["units"][0]["unit_id"]: {
            "mastered_with": "eav.mix.duck_and_master" if score_sha else "eav.mix.master", "score_sha256": score_sha}}}
        (folder / "timing.json").write_text(json.dumps(timing))

    def assert_nothing_staged(self):
        self.assertEqual(Edition.objects.get(slug="bicharak").live_revision_id, self.live.id)
        self.assertEqual(Revision.objects.filter(edition=self.live.edition).count(), 1)

    def test_stage_accepts_a_pending_record_without_any_approval(self):
        _, folder, _, evidence = self.pending()
        before = (Path(settings.BASE_DIR) / evidence).read_bytes()
        staged = self.stage(folder, evidence)
        self.assertEqual(staged["status"], "staged")
        draft = Revision.objects.get(pk=staged["revision_id"])
        self.assertEqual((draft.state, draft.access_policy["audio"]), ("draft", "free"))
        self.assertEqual((Path(settings.BASE_DIR) / evidence).read_bytes(), before)  # the file is never changed
        self.assertEqual(staged["evidence_ref"], f"{evidence}#sha256={hashlib.sha256(before).hexdigest()}")
        clearance = draft.validation_evidence["publication_clearance"]
        self.assertEqual(clearance["basis"], f"{NO_PERSON}_audio")
        self.assertEqual(clearance["no_person_approval"], ["audio", "reader"])
        for fmt in ("audio", "reader"):
            self.assertEqual({n["basis"] for n in rights_notes(draft, fmt)}, {NO_PERSON_NOTE}, fmt)
        # Nothing claims a person approved it.
        recorded = json.dumps(draft.validation_evidence) + "".join(r.evidence for r in draft.rights.all())
        for claim in ("owner-authorized", "owner_authorized", "owner-approved", "owner_approval", "review_item"):
            self.assertNotIn(claim, recorded)

    def test_a_pending_record_publishes_after_the_browser_report(self):
        _, folder, _, evidence = self.pending()
        staged = self.stage(folder, evidence)
        self.assertEqual(self.publish(self.browser(staged["content_sha256"]))["status"], "published")
        live = Edition.objects.get(slug="bicharak").live_revision
        self.assertEqual(live.validation_evidence["publication_clearance"]["basis"], f"{NO_PERSON}_audio")
        event = AuditEvent.objects.filter(action="revision.publish", entity_id=str(live.id)).first()
        self.assertNotIn("Owner-cleared", event.detail["reason"])

    def test_an_approved_record_keeps_its_owner_basis(self):
        _, _, _, _, staged = self.staged()
        clearance = Revision.objects.get(pk=staged["revision_id"]).validation_evidence["publication_clearance"]
        self.assertEqual(clearance["basis"], "owner_authorized_public_domain_term_evidence_audio")
        self.assertEqual(clearance["no_person_approval"], [])

    def test_every_other_draft_status_is_still_refused(self):
        source, folder, audio_sha, _ = self.pending()
        for number, status in enumerate(("DRAFT", "DRAFT_NOT_APPROVED: complete it", "draft_pending_owner_approval",
                                         " DRAFT_PENDING_OWNER_APPROVAL", "DRAFT_PENDING_OWNER_APPROVAL: held")):
            evidence = self.evidence(source, audio_sha, tag=f"status{number}", status=status, owner_approval=None)
            with self.subTest(status), self.assertRaisesMessage(CommandError, "still a draft"):
                self.stage(folder, evidence)
        self.assert_nothing_staged()

    def test_a_pending_record_without_an_explicit_null_approval_is_refused(self):
        source, folder, audio_sha, evidence = self.pending()
        filled = self.evidence(source, audio_sha, tag="filled", status=PENDING["status"])  # carries an owner_approval
        with self.assertRaisesMessage(CommandError, "still a draft"):
            self.stage(folder, filled)
        path = Path(settings.BASE_DIR) / evidence
        doc = json.loads(path.read_text())
        del doc["owner_approval"]
        path.write_text(json.dumps(doc))
        with self.assertRaisesMessage(CommandError, "still a draft"):
            self.stage(folder, evidence)
        self.assert_nothing_staged()

    def test_a_pending_record_that_fails_any_check_is_still_refused(self):
        source, folder, audio_sha, _ = self.pending()
        territories = list(settings.MAISON_PUBLICATION_TERRITORIES)
        cases = [("schema", {"schema": "other.v1"}, "Clearance evidence must be"),
                 ("slug", {"edition_slug": "another-book"}, "Clearance evidence must be"),
                 ("territories", {"territories": territories[1:]}, "territories"),
                 ("formats", {"formats": ["reader", "audio", "video"]}, "formats"),
                 ("text", {"source_content_sha256": "0" * 64}, "different live text hash"),
                 ("audio", {"audio_sha256": ["0" * 64]}, "audio_sha256"),
                 ("terms", {"term_per_territory": {territories[0]: "x"}}, "term_per_territory"),
                 ("licence", {"text_source_licence": None}, "text_source_licence"),
                 ("cover", {"cover_provenance": None}, "cover_provenance"),
                 ("music", {"dry_narration": False, "music": None}, "music")]
        for tag, override, message in cases:
            evidence = self.evidence(source, audio_sha, tag=tag,
                                     **{**PENDING, "dry_narration": True, "music": None, **override})
            with self.subTest(tag), self.assertRaisesMessage(CommandError, message):
                self.stage(folder, evidence)
        self.assert_nothing_staged()

    def test_dry_narration_record_with_score_mixed_still_refused(self):
        _, folder, _, evidence = self.pending(tag="mixed")
        self.with_score(folder, "b" * 64)
        with self.assertRaisesMessage(CommandError, "dry_narration"):
            self.stage(folder, evidence)
        self.assert_nothing_staged()


class WithdrawnNarrationRecordTests(TestCase):
    """The owner withdrew the seven Parler narration-only records on 30 November 2026 ("Withdraw them"). With no
    review page, only their status keeps them off the air."""

    def test_the_seven_withdrawn_records_are_refused(self):
        for slug in ("apad", "madhyabartini", "manbhanjan", "megh-o-roudra", "prayashchitta", "samapti", "thakurda"):
            with self.subTest(slug):
                doc = json.loads((EVIDENCE_DIR / f"audiovisual-clearance-{slug}-20261130.json").read_text(encoding="utf-8"))
                with self.assertRaises(CommandError):
                    check_approved(doc, doc["edition_slug"])


class AudiobookBundleTests(AudiovisualFixture):
    """Audiobook-profile rows: optional per-unit chapters and sentence timing (interface note 2026-11-27)."""
    DURATION = 30

    def audiobook_bundle(self, source, kbps=96, chapters="default", sentences=True, unmeasured=(), mutate=None):
        """One unit, mono MP3 at `kbps`; every paragraph gets its sentences evenly spread over its segment."""
        folder = self.tmp / "bundle"
        if folder.exists():
            shutil.rmtree(folder)
        folder.mkdir()
        mp3 = folder / "unit-01.mp3"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f"sine=frequency=440:duration={self.DURATION}",
                        "-ac", "1", "-ar", "44100", "-c:a", "libmp3lame", "-b:a", f"{kbps}k", str(mp3)], check=True)
        unit = source["units"][0]
        total = self.DURATION * 1000
        step = total // len(unit["paragraphs"])
        segments, rows = [], []
        for i, p in enumerate(unit["paragraphs"]):
            start, end = i * step, (i + 1) * step
            segments.append({"anchor_id": p["anchor_id"], "start_offset_chars": 0, "end_offset_chars": len(p["text"]),
                             "start_ms": start, "end_ms": end})
            spans = split_sentences(p["text"])
            if p["anchor_id"] in unmeasured:
                continue  # like eav: an unmeasured paragraph has no sentence rows
            part = (end - start) // len(spans)
            rows += [{"anchor_id": p["anchor_id"], "sentence_index": n, "start_ms": start + n * part,
                      "end_ms": end if n == len(spans) - 1 else start + (n + 1) * part} for n in range(len(spans))]
        row = {"unit_id": unit["unit_id"], "mp3": mp3.name, "segments": segments}
        if chapters == "default":
            chapters = [{"title": "Unit title", "start_ms": 0}, {"title": "Second", "start_ms": segments[1]["start_ms"]}]
        if chapters is not None:
            row["chapters"] = chapters
        if sentences:
            row["sentences"] = rows
        timing = {"units": [row]}
        if unmeasured:
            timing["provenance"] = {"profile": "audiobook", "units": {unit["unit_id"]: {"sentences_unmeasured": list(unmeasured)}}}
        if mutate:
            mutate(row, timing)
        (folder / "timing.json").write_text(json.dumps(timing))
        return folder, hashlib.sha256(mp3.read_bytes()).hexdigest()

    def read_source(self):
        self.publish_bicharak()
        return self.export()

    def test_read_bundle_accepts_chapters_and_sentences(self):
        source = self.read_source()
        folder, _ = self.audiobook_bundle(source, kbps=64)
        bundle = read_bundle(folder)
        row = bundle["rows"][0]
        self.assertEqual(row["chapters"][0], {"title": "Unit title", "start_ms": 0})
        self.assertEqual(row["sentences"][0]["sentence_index"], 0)
        self.assertEqual(bundle["files"]["unit-01.mp3"]["quality_kbps"], 64)

    def assert_refused(self, source, reason, **options):
        folder, _ = self.audiobook_bundle(source, kbps=64, **options)
        with self.assertRaises(CommandError) as caught:
            read_bundle(folder)
        message = str(caught.exception)
        self.assertIn(source["units"][0]["unit_id"], message)
        self.assertIn(reason, message)

    def test_read_bundle_rejects_chapters_not_increasing_or_past_duration(self):
        source = self.read_source()
        self.assert_refused(source, "chapters[1]", chapters=[{"title": "A", "start_ms": 100}, {"title": "B", "start_ms": 100}])
        self.assert_refused(source, "chapters[1]", chapters=[{"title": "A", "start_ms": 0}, {"title": "B", "start_ms": self.DURATION * 1000 + 1000}])
        self.assert_refused(source, "chapters must not be empty", chapters=[])
        self.assert_refused(source, "chapters[0]", chapters=[{"title": "", "start_ms": 0}])
        self.assert_refused(source, "chapters[0]", chapters=[{"title": "A", "start_ms": 0.5}])

    def test_read_bundle_rejects_sentence_index_gap_or_outside_anchor_segment(self):
        source = self.read_source()

        def gap(row, timing):
            counts = {}
            for r in row["sentences"]:
                counts[r["anchor_id"]] = counts.get(r["anchor_id"], 0) + 1
            anchor = next(k for k, v in counts.items() if v > 1)
            [r for r in row["sentences"] if r["anchor_id"] == anchor][1]["sentence_index"] = 5
        self.assert_refused(source, "sentence_index", mutate=gap)

        def outside(row, timing):
            row["sentences"][-1]["end_ms"] = self.DURATION * 1000 + 1
        self.assert_refused(source, "sentences[", mutate=outside)

        def other_anchor(row, timing):
            row["sentences"][1]["anchor_id"] = "no-such-anchor"
        self.assert_refused(source, "anchor", mutate=other_anchor)

        def overlap(row, timing):
            row["sentences"][1]["start_ms"] = row["sentences"][0]["start_ms"]
            row["sentences"][1]["end_ms"] = row["sentences"][0]["end_ms"]
        self.assert_refused(source, "sentences[1]", mutate=overlap)

        def short_segment(row, timing):
            row["segments"][-1]["end_ms"] -= 1
        self.assert_refused(source, "outside the segment", mutate=short_segment)

    def test_bicharak_has_a_multi_sentence_paragraph(self):
        source = self.read_source()
        self.assertTrue(any(len(split_sentences(p["text"])) > 1 for p in source["units"][0]["paragraphs"]))

    def test_read_bundle_refuses_sentence_rows_for_an_unmeasured_anchor(self):
        source = self.read_source()
        anchor = source["units"][0]["paragraphs"][0]["anchor_id"]
        self.assert_refused(source, "sentences_unmeasured",
                            mutate=lambda row, timing: timing.update(provenance={"units": {row["unit_id"]: {"sentences_unmeasured": [anchor]}}}))

    def test_old_bundle_with_malformed_provenance_imports_as_before(self):
        live = self.publish_bicharak()
        source = self.export()
        unit = source["units"][0]["unit_id"]
        for bad in ([], None, "text", {"units": []}, {"units": None}, {"units": {unit: []}},
                    {"units": {unit: {"sentences_unmeasured": None}}}, {"units": {unit: {"sentences_unmeasured": "x"}}}):
            with self.subTest(provenance=bad):
                folder, _ = self.bundle(source)
                timing = json.loads((folder / "timing.json").read_text())
                timing["provenance"] = bad
                (folder / "timing.json").write_text(json.dumps(timing))
                plan = Command().preflight(live, read_bundle(folder))
                self.assertEqual(len(plan), 1)
                self.assertIsNone(plan[0]["sentences"])

    def test_read_bundle_refuses_unknown_row_keys(self):
        source = self.read_source()
        self.assert_refused(source, "unexpected", mutate=lambda row, timing: row.update(extra=1))

    def test_old_bundle_without_new_keys_imports_unchanged(self):
        _, _, _, _, staged = self.staged()
        draft = Revision.objects.get(pk=staged["revision_id"])
        asset = Asset.objects.get(revision=draft, kind="audio_chapter")
        maps = list(TimingMap.objects.filter(revision=draft))
        self.assertEqual(len(maps), 1)
        self.assertEqual((maps[0].precision, maps[0].chapters, maps[0].asset_id), ("paragraph", [], asset.id))
        self.assertTrue(all("sentence_index" not in s for s in maps[0].segments))

    def stage_audiobook(self, **options):
        self.publish_bicharak()
        source = self.export()
        folder, audio_sha = self.audiobook_bundle(source, **options)
        staged = self.stage(folder, self.evidence(source, audio_sha))
        return source, Revision.objects.get(pk=staged["revision_id"])

    def test_stage_writes_paragraph_map_and_sentence_map_with_chapters(self):
        source, draft = self.stage_audiobook()
        asset = Asset.objects.get(revision=draft, kind="audio_chapter")
        paragraph = TimingMap.objects.get(revision=draft, asset=asset, precision="paragraph")
        sentence = TimingMap.objects.get(revision=draft, asset=asset, precision="sentence")
        self.assertEqual(TimingMap.objects.filter(revision=draft).count(), 2)
        self.assertEqual(paragraph.chapters, sentence.chapters)
        self.assertEqual([c["title"] for c in sentence.chapters], ["Unit title", "Second"])
        self.assertTrue(all("sentence_index" not in s for s in paragraph.segments))
        self.assertTrue(all(set(s) == {"anchor_id", "sentence_index", "start_ms", "end_ms", "start_offset_chars", "end_offset_chars"}
                            for s in sentence.segments))
        by_anchor = {}
        for s in sentence.segments:
            by_anchor.setdefault(s["anchor_id"], []).append(s)
        texts = {str(p.anchor_id): p.text for p in Paragraph.objects.filter(unit=asset.unit)}
        self.assertEqual(set(by_anchor), set(texts))
        for anchor, rows in by_anchor.items():
            self.assertEqual([r["sentence_index"] for r in rows], list(range(len(rows))))
            self.assertEqual([(r["start_offset_chars"], r["end_offset_chars"]) for r in rows], split_sentences(texts[anchor]))
        checks = {c["code"]: c["status"] for c in validate_revision(draft, prepared=prepare_revision_validation(draft.id))["checks"]}
        self.assertEqual(checks["timing_map"], "pass")

    def test_sentence_map_skips_unmeasured_anchors(self):
        self.publish_bicharak()
        source = self.export()
        skipped = source["units"][0]["paragraphs"][1]["anchor_id"]
        folder, audio_sha = self.audiobook_bundle(source, unmeasured=[skipped])
        staged = self.stage(folder, self.evidence(source, audio_sha))
        draft = Revision.objects.get(pk=staged["revision_id"])
        sentence = TimingMap.objects.get(revision=draft, precision="sentence")
        paragraph = TimingMap.objects.get(revision=draft, precision="paragraph")
        draft_anchor = {str(p.ordinal): str(p.anchor_id) for p in Paragraph.objects.filter(unit__revision=draft, unit__ordinal=1)}["2"]
        rows = [s for s in sentence.segments if s["anchor_id"] == draft_anchor]
        self.assertEqual(len(rows), 1)
        self.assertNotIn("sentence_index", rows[0])
        self.assertEqual(rows[0], next(s for s in paragraph.segments if s["anchor_id"] == draft_anchor))
        self.assertTrue(any("sentence_index" in s for s in sentence.segments))

    def test_stage_imports_a_64_kbps_mono_audiobook_that_serving_accepts(self):
        from library.services import prepared_audio
        _, draft = self.stage_audiobook(kbps=64)
        asset = Asset.objects.get(revision=draft, kind="audio_chapter")
        self.assertEqual(draft.validation_evidence["media_assets"][str(asset.id)]["quality_kbps"], 64)
        self.assertEqual(prepared_audio(asset)["quality_kbps"], 64)
        self.assertEqual(TimingMap.objects.filter(revision=draft).count(), 2)

    def test_export_lists_one_preferred_map_per_asset(self):
        _, draft = self.stage_audiobook()
        out = self.tmp / "draft-source.json"
        call_command("export_audiovisual_source", "bicharak", "--revision", str(draft.id), "--out", str(out), stdout=io.StringIO())
        maps = json.loads(out.read_text())["timing_maps"]
        sentence = TimingMap.objects.get(revision=draft, precision="sentence")
        self.assertEqual([(m["map_id"], m["precision"]) for m in maps], [(str(sentence.id), "sentence")])

    def test_chapters_without_sentences_store_on_the_paragraph_map_only(self):
        _, draft = self.stage_audiobook(sentences=False)
        maps = TimingMap.objects.filter(revision=draft)
        self.assertEqual([(m.precision, [c["title"] for c in m.chapters]) for m in maps], [("paragraph", ["Unit title", "Second"])])

    def test_stage_refuses_sentence_count_that_differs_from_the_text_before_any_mutation(self):
        live = self.publish_bicharak()
        source = self.export()

        def drop(row, timing):
            counts = {}
            for r in row["sentences"]:
                counts[r["anchor_id"]] = counts.get(r["anchor_id"], 0) + 1
            anchor = next(k for k, v in counts.items() if v > 1)
            last = max(i for i, r in enumerate(row["sentences"]) if r["anchor_id"] == anchor)
            del row["sentences"][last]
        folder, audio_sha = self.audiobook_bundle(source, mutate=drop)
        with self.assertRaises(CommandError):
            self.stage(folder, self.evidence(source, audio_sha))
        self.assertEqual(Revision.objects.filter(edition=live.edition).count(), 1)


class FilmCommandTests(AudiovisualFixture):
    """attach_audiovisual_film: a faststart H.264/AAC film plus captions on private R2, same gates as audio."""

    def film_bundle(self, unit_id, *, faststart=True, video_codec="libx264", vtt=b"WEBVTT\n\n00:00.000 --> 00:01.000\nHello\n",
                    folder_name="film-bundle", timing=None, **override):
        folder = self.tmp / folder_name
        if folder.exists():
            shutil.rmtree(folder)
        folder.mkdir()
        mp4 = folder / "film.mp4"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "color=c=black:s=64x64:d=1:r=10",
                        "-f", "lavfi", "-i", "sine=frequency=440:duration=1", "-c:v", video_codec, "-pix_fmt", "yuv420p",
                        "-c:a", "aac", "-shortest", *(["-movflags", "+faststart"] if faststart else []), str(mp4)], check=True)
        (folder / "film.vtt").write_bytes(vtt)
        unit = {"unit_id": unit_id, "mp4": "film.mp4", "vtt": "film.vtt",
                "mp4_sha256": hashlib.sha256(mp4.read_bytes()).hexdigest(),
                "vtt_sha256": hashlib.sha256(vtt).hexdigest(),
                "duration_ms": 987654, "bytes": mp4.stat().st_size}  # a wrong duration claim: the command measures
        if timing is not None:
            raw = timing if isinstance(timing, bytes) else json.dumps({**timing, "mp4_sha256": unit["mp4_sha256"]}).encode()
            (folder / "film.timing.json").write_bytes(raw)
            unit.update({"timing": "film.timing.json", "timing_sha256": hashlib.sha256(raw).hexdigest()})
        unit.update(override)
        (folder / "film.json").write_text(json.dumps({"schema": "earnalism.audiovisual-film-bundle.v1", "units": [unit]}))
        return folder, unit

    REF = "eav film --shots test-film: synthetic scene-timing, title card 10 ms (test fixture, not a measured film)"

    @classmethod
    def timing_doc(cls, source, **override):
        """A film timing map for the whole unit inside the 1 s test film: one segment per paragraph, plus a sentence map
        whose anchors are whole paragraphs (the other accepted shape)."""
        unit = source["units"][0]
        step = 900 // len(unit["paragraphs"])
        segments = [{"anchor_id": p["anchor_id"], "start_offset_chars": 0, "end_offset_chars": len(p["text"]),
                     "start_ms": 10 + i * step, "end_ms": 10 + (i + 1) * step - 1} for i, p in enumerate(unit["paragraphs"])]
        doc = {"schema": "earnalism.audiovisual-film-timing.v1", "unit_id": unit["unit_id"], "mp4_sha256": "0" * 64,
               "text_sha256": source["content_sha256"], "measurement_evidence_ref": cls.REF,
               "maps": [{"precision": "paragraph", "segments": segments}, {"precision": "sentence", "segments": segments}]}
        doc.update(override)
        return doc

    def film_evidence(self, source, video_shas, tag="film", **override):
        return self.evidence(source, None, tag=tag, **{"formats": ["reader", "video"], "video_sha256": list(video_shas),
                                                       "audio_sha256": None, **override})

    def film(self, *args):
        out = io.StringIO()
        call_command("attach_audiovisual_film", *args, stdout=out)
        return json.loads(out.getvalue().split("MAISON_OUT ", 1)[1])

    def stage_film(self, folder, evidence):
        return self.film("stage", "bicharak", "--publisher", str(self.publisher.public_id),
                         "--bundle", str(folder), "--evidence", evidence)

    def publish_film(self, report):
        return self.film("publish", "bicharak", "--publisher", str(self.publisher.public_id), "--browser-report", report)

    def staged_film(self):
        old = self.publish_bicharak()
        source = self.export()
        folder, unit = self.film_bundle(source["units"][0]["unit_id"])
        evidence = self.film_evidence(source, [unit["mp4_sha256"]])
        return old, source, folder, unit, evidence, self.stage_film(folder, evidence)

    def assert_nothing_staged(self, live):
        self.assertEqual(Edition.objects.get(slug="bicharak").live_revision_id, live.id)
        self.assertEqual(Revision.objects.filter(edition=live.edition).count(), 1)
        self.assertFalse(Asset.objects.filter(kind__in=["video", "video_captions"]).exists())

    def test_stage_accepts_a_pending_film_record_and_says_no_person_approved_it(self):
        self.publish_bicharak()
        source = self.export()
        folder, unit = self.film_bundle(source["units"][0]["unit_id"])
        staged = self.stage_film(folder, self.film_evidence(source, [unit["mp4_sha256"]], **PENDING))
        self.assertEqual(staged["status"], "staged")
        draft = Revision.objects.get(pk=staged["revision_id"])
        clearance = draft.validation_evidence["publication_clearance"]
        self.assertEqual((clearance["basis"], clearance["no_person_approval"]), (f"{NO_PERSON}_video", ["reader", "video"]))
        self.assertEqual({n["basis"] for n in rights_notes(draft, "video")}, {NO_PERSON_NOTE})

    def test_stage_refuses_a_pending_film_record_that_fails_a_check(self):
        live = self.publish_bicharak()
        source = self.export()
        folder, unit = self.film_bundle(source["units"][0]["unit_id"])
        with self.assertRaisesMessage(CommandError, "video_sha256"):
            self.stage_film(folder, self.film_evidence(source, ["0" * 64], **PENDING))
        with self.assertRaisesMessage(CommandError, "cover_provenance"):
            self.stage_film(folder, self.film_evidence(source, [unit["mp4_sha256"]], tag="cover",
                                                       cover_provenance=None, **PENDING))
        self.assert_nothing_staged(live)

    # --- stage --------------------------------------------------------------------------------------
    def test_stage_creates_r2_video_and_captions_on_draft(self):
        old, source, _, unit, _, staged = self.staged_film()
        self.assertEqual(staged["status"], "staged")
        self.assertEqual(Edition.objects.get(slug="bicharak").live_revision_id, old.id)
        draft = Revision.objects.get(pk=staged["revision_id"])
        self.assertEqual((draft.state, staged["content_sha256"]), ("draft", draft.content_sha256))
        self.assertNotIn("browser", draft.validation_evidence)
        video = Asset.objects.get(revision=draft, kind="video")
        self.assertEqual((video.provider, video.state, video.content_type, video.sha256, video.bytes, video.unit.ordinal),
                         ("r2", "ready", "video/mp4", unit["mp4_sha256"], unit["bytes"], 1))
        self.assertTrue(900 <= video.duration_ms <= 1200, video.duration_ms)  # ffprobe-measured, not the bundle's 987654
        captions = Asset.objects.get(revision=draft, kind="video_captions")
        self.assertEqual((captions.provider, captions.state, captions.content_type, captions.sha256, captions.unit_id),
                         ("r2", "ready", "text/vtt", unit["vtt_sha256"], video.unit_id))
        self.assertEqual(draft.access_policy["video"], "free")
        self.assertEqual(staged["asset_sha256"], {str(a.id): a.sha256 for a in draft.assets.filter(state="ready")})
        clearance = draft.validation_evidence["publication_clearance"]
        self.assertEqual((clearance["formats"], clearance["asset_sha256"]), (["reader", "video"], staged["asset_sha256"]))
        self.assertTrue(draft.rights.filter(format="video", action="read", approved=True, test_only=False).exists())
        proof = draft.validation_evidence["media_assets"][str(video.id)]
        self.assertEqual((proof["sha256"], proof["duration_ms"], proof["faststart"]), (video.sha256, video.duration_ms, True))
        checks = {c["code"]: c["status"] for c in validate_revision(draft, prepared=prepare_revision_validation(draft.id))["checks"]}
        self.assertEqual({k for k, v in checks.items() if v == "fail"}, {"browser"}, checks)
        self.assertTrue(AuditEvent.objects.filter(actor=self.publisher, action="asset.complete", entity_id=str(video.id),
                                                  detail__channel="server_job").exists())

    # --- film timing map (docs/interface-notes/2026-11-27-film-timing-map.md) -------------------------
    def stage_with_timing(self, tag="timing", **override):
        source = self.export()
        folder, unit = self.film_bundle(source["units"][0]["unit_id"], timing=self.timing_doc(source, **override))
        return source, folder, unit, self.stage_film(folder, self.film_evidence(source, [unit["mp4_sha256"]], tag=tag))

    def test_stage_stores_a_valid_film_timing_map(self):
        old = self.publish_bicharak()
        source, folder, unit, staged = self.stage_with_timing()
        draft = Revision.objects.get(pk=staged["revision_id"])
        video = Asset.objects.get(revision=draft, kind="video")
        maps = list(TimingMap.objects.filter(revision=draft).order_by("precision"))
        self.assertEqual([(m.asset_id, m.precision, m.measured, m.text_sha256, m.asset_sha256) for m in maps],
                         [(video.id, p, True, draft.content_sha256, video.sha256) for p in ("paragraph", "sentence")])
        draft_anchors = [str(a) for a in Paragraph.objects.filter(unit=video.unit).order_by("ordinal").values_list("anchor_id", flat=True)]
        self.assertEqual([seg["anchor_id"] for seg in maps[0].segments], draft_anchors)  # re-anchored to the clone
        self.assertNotEqual(draft_anchors, [p["anchor_id"] for p in source["units"][0]["paragraphs"]])
        self.assertEqual([(m["precision"], m["asset_id"]) for m in staged["timing_maps"]], [("paragraph", str(video.id)), ("sentence", str(video.id))])
        self.assertEqual({m["map_id"] for m in staged["timing_maps"]}, {str(m.id) for m in maps})
        for m in maps:
            audit = AuditEvent.objects.get(actor=self.publisher, action="timing_map.create", entity_id=str(m.id))
            self.assertEqual(audit.detail, {"asset_id": str(video.id), "asset_sha256": video.sha256, "precision": m.precision,
                                            "measurement_evidence_ref": self.REF, "channel": "server_job"})
        proof = draft.validation_evidence["media_assets"][str(video.id)]
        self.assertEqual((proof["measurement_evidence_ref"], proof["timing_sha256"], sorted(proof["timing_map_ids"])),
                         (self.REF, hashlib.sha256((folder / "film.timing.json").read_bytes()).hexdigest(), sorted(str(m.id) for m in maps)))
        self.assertIn("ffprobe:", proof["measurement_evidence"])
        checks = {c["code"]: c["status"] for c in validate_revision(draft, prepared=prepare_revision_validation(draft.id))["checks"]}
        self.assertEqual({k for k, v in checks.items() if v == "fail"}, {"browser"}, checks)
        again = self.stage_film(folder, self.film_evidence(source, [unit["mp4_sha256"]], tag="timing"))
        self.assertEqual((again["revision_id"], again["timing_maps"]), (staged["revision_id"], staged["timing_maps"]))
        self.assertEqual(TimingMap.objects.filter(revision=draft).count(), 2)
        self.assertEqual(Edition.objects.get(slug="bicharak").live_revision_id, old.id)

    def test_audiovisual_source_export_lists_only_audio_maps(self):
        self.publish_bicharak()
        _, _, _, staged = self.stage_with_timing(tag="export")
        out = self.tmp / "draft-source.json"
        call_command("export_audiovisual_source", "bicharak", "--revision", staged["revision_id"], "--out", str(out), stdout=io.StringIO())
        self.assertEqual(json.loads(out.read_text())["timing_maps"], [])
        self.assertEqual(TimingMap.objects.filter(revision_id=staged["revision_id"], asset__kind="video").count(), 2)

    def test_stage_refuses_an_invalid_film_timing_map_and_writes_nothing(self):
        from unittest.mock import patch
        live = self.publish_bicharak()
        source = self.export()
        unit_id = source["units"][0]["unit_id"]
        doc = self.timing_doc(source)
        late = json.loads(json.dumps(doc))
        late["maps"][0]["segments"][-1]["end_ms"] = 5000  # past the 1 s film: only the savepoint dry run can see it
        split = json.loads(json.dumps(doc))
        split["maps"][0]["segments"][0]["end_offset_chars"] -= 1
        cases = [("badtext", self.timing_doc(source, text_sha256="f" * 64), "text_sha256"),
                 ("badunit", self.timing_doc(source, unit_id="not-the-unit"), "unit_id"),
                 ("noref", self.timing_doc(source, measurement_evidence_ref="  "), "measurement_evidence_ref"),
                 ("split", split, "whole-paragraph"),
                 ("late", late, "film map")]
        for tag, timing, message in cases:
            folder, unit = self.film_bundle(unit_id, timing=timing)
            with self.subTest(tag), patch("library.storage.put_private_file") as upload, self.assertRaisesMessage(CommandError, message):
                self.stage_film(folder, self.film_evidence(source, [unit["mp4_sha256"]], tag=tag))
            self.assertNotIn("video/mp4", [call.args[2] for call in upload.call_args_list])  # refused before the film uploads
            self.assertEqual(Edition.objects.get(slug="bicharak").live_revision_id, live.id)
            self.assertFalse(Asset.objects.filter(kind__in=["video", "video_captions"]).exists())
            self.assertFalse(TimingMap.objects.exists())
            self.assertFalse(AuditEvent.objects.filter(action__in=["timing_map.create", "asset.complete"], detail__kind="video").exists())
            self.assertEqual(Revision.objects.filter(edition=live.edition).count(), 1)  # refused before any clone
        folder, unit = self.film_bundle(unit_id, timing=doc, timing_sha256="a" * 64)
        with self.subTest("hash"), self.assertRaisesMessage(CommandError, "timing_sha256"):
            self.stage_film(folder, self.film_evidence(source, [unit["mp4_sha256"]], tag="hash"))
        folder, unit = self.film_bundle(unit_id, timing=b"{not json")
        with self.subTest("notjson"), self.assertRaisesMessage(CommandError, "not JSON"):
            self.stage_film(folder, self.film_evidence(source, [unit["mp4_sha256"]], tag="notjson"))
        self.assert_nothing_staged(live)
        folder, unit = self.film_bundle(unit_id, timing=doc)
        staged = self.stage_film(folder, self.film_evidence(source, [unit["mp4_sha256"]], tag="retry"))  # a valid map still stages
        self.assertEqual(len(staged["timing_maps"]), 2)

    def test_refused_map_then_corrected_bundle_reuses_one_clone_and_keeps_staged_audio(self):
        live = self.publish_bicharak()
        source = self.export()
        unit_id = source["units"][0]["unit_id"]
        folder, audio_sha = self.bundle(source)
        audio = self.stage(folder, self.evidence(source, audio_sha, formats=["reader", "audio"], tag="audio"))
        bad = self.timing_doc(source)
        bad["maps"][0]["segments"][-1]["end_ms"] = 5000
        folder, unit = self.film_bundle(unit_id, timing=bad)
        evidence = self.film_evidence(source, [unit["mp4_sha256"]], tag="both", formats=["reader", "audio", "video"])
        with self.assertRaisesMessage(CommandError, "film map"):
            self.stage_film(folder, evidence)
        self.assertEqual(Revision.objects.filter(edition=live.edition).count(), 2)  # live + the staged audio draft only
        folder, unit = self.film_bundle(unit_id, timing=self.timing_doc(source))
        staged = self.stage_film(folder, self.film_evidence(source, [unit["mp4_sha256"]], tag="both", formats=["reader", "audio", "video"]))
        self.assertEqual(staged["revision_id"], audio["revision_id"])
        self.assertEqual(Revision.objects.filter(edition=live.edition).count(), 2)
        draft = Revision.objects.get(pk=staged["revision_id"])
        self.assertEqual(draft.assets.filter(kind="audio_chapter").count(), 1)
        self.assertEqual(draft.assets.filter(kind="video").count(), 1)
        self.assertEqual(draft.timing_maps.filter(asset__kind="video").count(), 2)

    def test_stage_warns_when_the_film_has_no_timing_map(self):
        self.publish_bicharak()
        source = self.export()
        folder, unit = self.film_bundle(source["units"][0]["unit_id"])
        out = io.StringIO()
        call_command("attach_audiovisual_film", "stage", "bicharak", "--publisher", str(self.publisher.public_id), "--bundle", str(folder),
                     "--evidence", self.film_evidence(source, [unit["mp4_sha256"]], tag="warn"), stdout=out)
        self.assertIn("Watch will open at the part start", out.getvalue())

    def test_stage_without_a_timing_map_keeps_today_behaviour(self):
        _, source, folder, unit, _, staged = self.staged_film()
        self.assertEqual(staged["timing_maps"], [])
        self.assertFalse(TimingMap.objects.exists())
        draft = Revision.objects.get(pk=staged["revision_id"])
        proof = draft.validation_evidence["media_assets"][str(Asset.objects.get(revision=draft, kind="video").id)]
        self.assertNotIn("measurement_evidence_ref", proof)
        self.assertNotIn("timing_map_ids", proof)
        self.assertEqual(set(json.loads((folder / "film.json").read_text())["units"][0]), {"unit_id", "mp4", "vtt", "mp4_sha256",
                                                                                              "vtt_sha256", "duration_ms", "bytes"})

    def derived_label_bundle(self, **override):
        old = self.publish_bicharak()
        source = self.export()
        locale = Edition.objects.get(slug="bicharak").locale
        other = "en" if locale != "en" else "bn"
        folder, unit = self.film_bundle(source["units"][0]["unit_id"], **{"language": other, "ai_translation_label": "AI translation", **override})
        return old, source, folder, unit, locale, other

    def test_derived_language_film_records_its_language_and_label(self):
        old, source, folder, unit, _, other = self.derived_label_bundle()
        staged = self.stage_film(folder, self.film_evidence(source, [unit["mp4_sha256"]]))
        draft = Revision.objects.get(pk=staged["revision_id"])
        proof = draft.validation_evidence["media_assets"][str(Asset.objects.get(revision=draft, kind="video").id)]
        self.assertEqual((proof["language"], proof["ai_translation_label"]), (other, "AI translation"))

    def test_a_film_without_label_keys_records_none(self):
        _, _, _, _, _, staged = self.staged_film()
        draft = Revision.objects.get(pk=staged["revision_id"])
        proof = draft.validation_evidence["media_assets"][str(Asset.objects.get(revision=draft, kind="video").id)]
        self.assertNotIn("language", proof)
        self.assertNotIn("ai_translation_label", proof)

    def test_label_contract_refusals(self):
        from django.core.management.base import CommandError
        old, source, folder, unit, _, _ = self.derived_label_bundle()
        base = json.loads((folder / "film.json").read_text())
        evidence = self.film_evidence(source, [unit["mp4_sha256"]])
        for name, change in (("only language", {"ai_translation_label": None}), ("only label", {"language": None}),
                             ("wrong label", {"ai_translation_label": "Machine translated"}),
                             ("label in lower case", {"ai_translation_label": "ai translation"}),
                             ("non-string language", {"language": 7})):
            with self.subTest(name):
                doc = json.loads(json.dumps(base))
                for key, value in change.items():
                    doc["units"][0].pop(key) if value is None else doc["units"][0].__setitem__(key, value)
                (folder / "film.json").write_text(json.dumps(doc))
                with self.assertRaises(CommandError):
                    self.stage_film(folder, evidence)
                self.assert_nothing_staged(old)

    def test_label_with_the_source_language_is_refused(self):
        from django.core.management.base import CommandError
        old = self.publish_bicharak()
        source = self.export()
        locale = Edition.objects.get(slug="bicharak").locale
        folder, unit = self.film_bundle(source["units"][0]["unit_id"], language=locale, ai_translation_label="AI translation")
        with self.assertRaises(CommandError):
            self.stage_film(folder, self.film_evidence(source, [unit["mp4_sha256"]]))
        self.assert_nothing_staged(old)

    def test_film_upload_budget_scales_with_size(self):
        from operations.management.commands.attach_audiovisual_film import film_upload_seconds
        self.assertEqual(film_upload_seconds(1), 300)
        self.assertEqual(film_upload_seconds(600 * 1024 * 1024), 300)
        self.assertEqual(film_upload_seconds(600 * 1024 * 1024 + 1), 301)
        self.assertEqual(film_upload_seconds(1073741824), 512)  # a 1 GiB film at a 2 MiB/s floor

    def test_stage_passes_scaled_upload_budget_and_reports_progress(self):
        from unittest.mock import patch
        from library import storage
        from operations.management.commands.attach_audiovisual_film import film_upload_seconds
        self.publish_bicharak()
        source = self.export()
        folder, unit = self.film_bundle(source["units"][0]["unit_id"])
        evidence = self.film_evidence(source, [unit["mp4_sha256"]])
        real = storage.put_private_file
        with patch("library.storage.put_private_file", side_effect=real) as upload:
            out = io.StringIO()
            call_command("attach_audiovisual_film", "stage", "bicharak", "--publisher", str(self.publisher.public_id),
                         "--bundle", str(folder), "--evidence", evidence, stdout=out)
        budgets = {call.args[2]: call.kwargs.get("max_seconds") for call in upload.call_args_list}
        self.assertEqual(budgets["video/mp4"], film_upload_seconds(unit["bytes"]))
        progress = out.getvalue().split("MAISON_OUT ", 1)[0]
        self.assertRegex(progress, r"film upload start: unit 1, [0-9.]+ MB, budget \d+ s")
        self.assertRegex(progress, r"film upload done: unit 1, [0-9.]+ MB in [0-9.]+ s")

    def test_stage_refuses_non_faststart(self):
        live = self.publish_bicharak()
        source = self.export()
        folder, unit = self.film_bundle(source["units"][0]["unit_id"], faststart=False)
        with self.assertRaisesMessage(CommandError, "faststart"):
            self.stage_film(folder, self.film_evidence(source, [unit["mp4_sha256"]]))
        self.assert_nothing_staged(live)

    def test_stage_refuses_hash_mismatch(self):
        live = self.publish_bicharak()
        source = self.export()
        unit_id = source["units"][0]["unit_id"]
        folder, unit = self.film_bundle(unit_id, mp4_sha256="a" * 64)
        with self.subTest("bundle mp4"), self.assertRaisesMessage(CommandError, "mp4_sha256"):
            self.stage_film(folder, self.film_evidence(source, ["a" * 64], tag="mp4"))
        folder, unit = self.film_bundle(unit_id, vtt_sha256="b" * 64)
        with self.subTest("bundle vtt"), self.assertRaisesMessage(CommandError, "vtt_sha256"):
            self.stage_film(folder, self.film_evidence(source, [unit["mp4_sha256"]], tag="vtt"))
        folder, unit = self.film_bundle(unit_id)
        with self.subTest("evidence"), self.assertRaisesMessage(CommandError, "video_sha256"):
            self.stage_film(folder, self.film_evidence(source, ["c" * 64], tag="evidence"))
        self.assert_nothing_staged(live)

    def test_stage_refuses_evidence_without_video_format(self):
        live = self.publish_bicharak()
        source = self.export()
        folder, unit = self.film_bundle(source["units"][0]["unit_id"])
        with self.assertRaisesMessage(CommandError, "video"):
            self.stage_film(folder, self.film_evidence(source, [unit["mp4_sha256"]], formats=["reader", "audio"]))
        self.assert_nothing_staged(live)

    def test_stage_refuses_bad_media(self):
        live = self.publish_bicharak()
        source = self.export()
        unit_id = source["units"][0]["unit_id"]
        cases = [("codec", {"video_codec": "mpeg4"}, "H.264"),
                 ("vtt", {"vtt": b"1\n00:00:00,000 --> 00:00:01,000\nHello\n"}, "WEBVTT"),
                 ("bytes", {"bytes": 1}, "bytes")]
        for tag, kwargs, message in cases:
            folder, unit = self.film_bundle(unit_id, **kwargs)
            with self.subTest(tag), self.assertRaisesMessage(CommandError, message):
                self.stage_film(folder, self.film_evidence(source, [unit["mp4_sha256"]], tag=tag))
        folder, unit = self.film_bundle(unit_id)
        (folder / "notes.txt").write_text("not part of the bundle")
        with self.assertRaisesMessage(CommandError, "notes.txt"):
            self.stage_film(folder, self.film_evidence(source, [unit["mp4_sha256"]], tag="extra"))
        self.assert_nothing_staged(live)

    def test_stage_rerun_is_idempotent(self):
        _, _, folder, _, evidence, staged = self.staged_film()
        revisions, assets, rights = Revision.objects.count(), Asset.objects.count(), self.count_rights()
        again = self.stage_film(folder, evidence)
        self.assertEqual((again["status"], again["revision_id"], again["content_sha256"], again["asset_sha256"]),
                         ("staged", staged["revision_id"], staged["content_sha256"], staged["asset_sha256"]))
        self.assertEqual((Revision.objects.count(), Asset.objects.count(), self.count_rights()), (revisions, assets, rights))

    @staticmethod
    def count_rights():
        from library.models import Rights
        return Rights.objects.count()

    # --- publish ------------------------------------------------------------------------------------
    def film_browser(self, sha, checks=None, tag="film"):
        return self.browser(sha, checks={"video_playback": True} if checks is None else checks, tag=tag)

    def test_publish_refuses_without_browser_report(self):
        old, _, _, _, _, staged = self.staged_film()
        cases = [("missing", "docs/evidence/audiovisual-browser-missing-test-only.json", "browser report"),
                 ("otherhash", self.film_browser(old.content_sha256, tag="otherhash"), "browser report"),
                 ("failed", self.browser(staged["content_sha256"], status="fail", checks={"video_playback": True}, tag="failed"),
                  "browser report"),
                 ("audioonly", self.film_browser(staged["content_sha256"], checks={"audio_playback": True}, tag="audioonly"),
                  "video playback"),
                 ("videofalse", self.film_browser(staged["content_sha256"], checks={"video_playback": False}, tag="videofalse"),
                  "video playback")]
        for tag, report, message in cases:
            with self.subTest(tag), self.assertRaisesMessage(CommandError, message):
                self.publish_film(report)
        with self.assertRaises(CommandError):
            self.film("publish", "bicharak", "--publisher", str(self.publisher.public_id))
        draft = Revision.objects.get(pk=staged["revision_id"])
        self.assertEqual(draft.state, "draft")
        self.assertNotIn("browser", draft.validation_evidence)
        self.assertEqual(Edition.objects.get(slug="bicharak").live_revision_id, old.id)

    def test_publish_with_matching_report_goes_live_with_film(self):
        old, _, folder, unit, evidence, staged = self.staged_film()
        result = self.publish_film(self.film_browser(staged["content_sha256"]))
        live = Edition.objects.get(slug="bicharak").live_revision
        self.assertEqual((result["status"], str(live.id), live.state), ("published", staged["revision_id"], "live"))
        self.assertEqual(Revision.objects.get(pk=old.id).state, "retired")
        self.assertEqual(Asset.objects.get(revision=live, kind="video").sha256, unit["mp4_sha256"])
        report = validate_revision(live, prepared=prepare_revision_validation(live.id))
        checks = {c["code"]: c["status"] for c in report["checks"]}
        self.assertEqual(report["status"], "pass", checks)
        self.assertEqual((checks["publication_clearance"], checks["media"], checks["publication_regions"]), ("pass", "pass", "pass"))
        revisions, assets = Revision.objects.count(), Asset.objects.count()
        self.assertEqual(self.stage_film(folder, evidence)["status"], "already_live")
        self.assertEqual(self.publish_film(self.film_browser(staged["content_sha256"], tag="again"))["status"], "already_live")
        self.assertEqual((Revision.objects.count(), Asset.objects.count()), (revisions, assets))

    # --- audio and film share one draft -------------------------------------------------------------
    def assert_combined(self, draft_id):
        draft = Revision.objects.get(pk=draft_id)
        self.assertEqual(Revision.objects.filter(edition=draft.edition, state="draft").count(), 1)
        self.assertEqual(sorted(draft.assets.filter(kind__in=["audio_chapter", "video", "video_captions"]).values_list("kind", flat=True)),
                         ["audio_chapter", "video", "video_captions"])
        self.assertEqual((draft.access_policy["audio"], draft.access_policy["video"]), ("free", "free"))
        clearance = draft.validation_evidence["publication_clearance"]
        self.assertEqual(clearance["formats"], ["reader", "audio", "video"])
        self.assertEqual(clearance["asset_sha256"], {str(a.id): a.sha256 for a in draft.assets.filter(state="ready")})
        checks = {c["code"]: c["status"] for c in validate_revision(draft, prepared=prepare_revision_validation(draft.id))["checks"]}
        self.assertEqual({k for k, v in checks.items() if v == "fail"}, {"browser"}, checks)
        return draft

    def test_audio_then_film_share_one_draft_and_publish_together(self):
        old, _, _, _, audio = self.staged()
        source = self.export()
        folder, unit = self.film_bundle(source["units"][0]["unit_id"])
        film = self.stage_film(folder, self.film_evidence(source, [unit["mp4_sha256"]]))
        self.assertEqual(film["revision_id"], audio["revision_id"])
        draft = self.assert_combined(film["revision_id"])
        with self.assertRaisesMessage(CommandError, "audio playback"):
            self.publish_film(self.film_browser(draft.content_sha256, tag="videoonly"))
        with self.assertRaisesMessage(CommandError, "video playback"):
            self.publish(self.browser(draft.content_sha256, tag="audioonly"))
        result = self.publish_film(self.film_browser(draft.content_sha256, checks={"audio_playback": True, "video_playback": True}))
        live = Edition.objects.get(slug="bicharak").live_revision
        self.assertEqual((result["status"], str(live.id)), ("published", str(draft.id)))
        self.assertEqual(validate_revision(live, prepared=prepare_revision_validation(live.id))["status"], "pass")
        self.assertEqual(Revision.objects.get(pk=old.id).state, "retired")

    def test_film_then_audio_share_one_draft(self):
        _, source, _, _, _, film = self.staged_film()
        folder, audio_sha = self.bundle(source)
        audio = self.stage(folder, self.evidence(source, audio_sha, tag="audio"))
        self.assertEqual(audio["revision_id"], film["revision_id"])
        self.assert_combined(audio["revision_id"])

    # --- a live revision already offering the other medium is refused before any mutation ----------
    def test_film_refused_when_live_revision_offers_audio(self):
        _, _, _, _, staged = self.staged()
        self.publish(self.browser(staged["content_sha256"]))
        live = Edition.objects.get(slug="bicharak").live_revision
        source = self.export()
        folder, unit = self.film_bundle(source["units"][0]["unit_id"])
        revisions, assets = Revision.objects.count(), Asset.objects.count()
        with self.assertRaisesMessage(CommandError, "already offers audio"):
            self.stage_film(folder, self.film_evidence(source, [unit["mp4_sha256"]]))
        self.assertEqual((Revision.objects.count(), Asset.objects.count()), (revisions, assets))
        self.assertEqual(Edition.objects.get(slug="bicharak").live_revision_id, live.id)
        self.assertFalse(Asset.objects.filter(kind__in=["video", "video_captions"]).exists())
        self.assertEqual(list(Path(settings.MEDIA_ROOT).rglob("*.mp4")), [])  # nothing uploaded

    def test_audio_refused_when_live_revision_offers_film(self):
        _, _, _, _, _, staged = self.staged_film()
        self.publish_film(self.film_browser(staged["content_sha256"]))
        live = Edition.objects.get(slug="bicharak").live_revision
        source = self.export()
        folder, audio_sha = self.bundle(source)
        revisions, assets = Revision.objects.count(), Asset.objects.count()
        with self.assertRaisesMessage(CommandError, "already offers video"):
            self.stage(folder, self.evidence(source, audio_sha, tag="audio"))
        self.assertEqual((Revision.objects.count(), Asset.objects.count()), (revisions, assets))
        self.assertEqual(Edition.objects.get(slug="bicharak").live_revision_id, live.id)
        self.assertFalse(Asset.objects.filter(kind="audio_chapter").exists())


class AudiovisualPreviewCommandTests(TestCase):
    """stage-preview: one owner-approved bounded sample on a clone of the live chapter-audio revision."""
    # The chapter-audio helpers, without re-running that class's tests.
    A = AudiovisualCommandTests
    setUp, APPROVAL, complete_record = A.setUp, A.APPROVAL, staticmethod(A.complete_record)
    publish_stage, publish_bicharak, export, bundle = A.publish_stage, A.publish_bicharak, A.export, A.bundle
    evidence, attach, stage, browser, publish = A.evidence, A.attach, A.stage, A.browser, A.publish
    del A

    def live_with_audio(self):
        self.publish_bicharak()
        source = self.export()
        folder, audio_sha = self.bundle(source)
        staged = self.stage(folder, self.evidence(source, audio_sha, tag="chapters"))
        self.publish(self.browser(staged["content_sha256"], tag="chapters"))
        return Edition.objects.get(slug="bicharak").live_revision, source, audio_sha

    def clip(self, audio_sha, seconds=2, kbps=96, tag="clip", **override):
        from library.production_handoff import HandoffError, measure_mp3
        folder = self.tmp / f"preview-{tag}"
        folder.mkdir()
        mp3 = folder / "preview.mp3"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f"sine=frequency=330:duration={seconds}", "-ac", "1",
                        "-ar", "44100", "-c:a", "libmp3lame", "-b:a", f"{kbps}k", str(mp3)], check=True)
        try:
            measured = measure_mp3(mp3)["duration_ms"]
        except HandoffError:
            measured = seconds * 1000
        sha = hashlib.sha256(mp3.read_bytes()).hexdigest()
        stated = {"sha256": sha, "bytes": mp3.stat().st_size, "duration_ms": measured, "quality_kbps": kbps,
                  "content_type": "audio/mpeg", "prepared": True, "source_mp3_sha256": audio_sha, "unit_id": "stale-source-unit",
                  "measurement_evidence": "synthetic test only: ffmpeg sine, libmp3lame"}
        stated.update(override)
        (folder / "preview.json").write_text(json.dumps(stated))
        return mp3, folder / "preview.json", sha

    def stage_preview(self, mp3, preview_json, evidence):
        return self.attach("stage-preview", "bicharak", "--publisher", str(self.publisher.public_id), "--clip", str(mp3),
                           "--preview-json", str(preview_json), "--evidence", evidence)

    def preview_staged(self):
        live, source, audio_sha = self.live_with_audio()
        mp3, preview_json, sha = self.clip(audio_sha)
        args = (mp3, preview_json, self.evidence(source, audio_sha, tag="preview", preview_sha256=sha))
        return live, audio_sha, sha, args, self.stage_preview(*args)

    def assert_no_clone(self, live):
        self.assertEqual(Edition.objects.get(slug="bicharak").live_revision_id, live.id)
        self.assertFalse(Asset.objects.filter(kind="preview_audio").exists())
        self.assertFalse(Revision.objects.filter(edition=live.edition, state="draft").exists())

    def test_stage_preview_keeps_chapter_audio_and_stays_draft(self):
        live, audio_sha, sha, args, staged = self.preview_staged()
        self.assertEqual(staged["status"], "staged")
        self.assertEqual(Edition.objects.get(slug="bicharak").live_revision_id, live.id)
        draft = Revision.objects.get(pk=staged["revision_id"])
        self.assertEqual((draft.state, staged["content_sha256"]), ("draft", draft.content_sha256))
        self.assertNotIn("browser", draft.validation_evidence)
        sample = Asset.objects.get(revision=draft, kind="preview_audio")
        self.assertEqual((sample.sha256, sample.provider, sample.state, sample.unit.ordinal, sample.content_type),
                         (sha, "r2", "ready", 1, "audio/mpeg"))
        proof = draft.validation_evidence["audio_preview"]
        self.assertEqual((proof["asset_id"], proof["unit_id"], proof["sha256"], proof["duration_ms"], proof["quality_kbps"],
                          proof["re_encoded"]), (str(sample.id), str(sample.unit_id), sha, sample.duration_ms, 96, False))
        chapter = Asset.objects.get(revision=draft, kind="audio_chapter")
        self.assertEqual(chapter.sha256, audio_sha)
        self.assertTrue(TimingMap.objects.filter(revision=draft, asset=chapter, measured=True, text_sha256=draft.content_sha256).exists())
        self.assertIn(str(chapter.id), draft.validation_evidence["offline_piece_manifests"])
        self.assertEqual(draft.validation_evidence["publication_clearance"]["asset_sha256"], staged["asset_sha256"])
        self.assertTrue(draft.rights.filter(format="audio", action="preview", approved=True, test_only=False).exists())
        checks = {c["code"]: c["status"] for c in validate_revision(draft, prepared=prepare_revision_validation(draft.id))["checks"]}
        self.assertEqual({k for k, v in checks.items() if v == "fail"}, {"browser"}, checks)
        self.assertEqual(checks["audio_preview"], "pass")
        revisions, assets = Revision.objects.count(), Asset.objects.count()
        again = self.stage_preview(*args)
        self.assertEqual((again["status"], again["revision_id"], again["asset_sha256"]),
                         ("staged", staged["revision_id"], staged["asset_sha256"]))
        self.assertEqual((Revision.objects.count(), Asset.objects.count()), (revisions, assets))

    def test_stage_preview_refuses_without_exact_owner_approval(self):
        live, source, audio_sha = self.live_with_audio()
        mp3, preview_json, sha = self.clip(audio_sha)
        review_only = {"owner_reviews": {"preview": "\"Preview approved\" (synthetic test only)"}}
        cases = [("none", review_only, "preview_sha256"), ("other", {"preview_sha256": "0" * 64}, "preview_sha256"),
                 ("draft", {"preview_sha256": sha, "status": "DRAFT_NOT_APPROVED"}, "draft"),
                 ("noowner", {"preview_sha256": sha, "owner_approval": None}, "owner_approval")]
        for tag, override, message in cases:
            with self.subTest(tag), self.assertRaisesMessage(CommandError, message):
                self.stage_preview(mp3, preview_json, self.evidence(source, audio_sha, tag=f"preview-{tag}", **override))
        self.assert_no_clone(live)

    def test_stage_preview_accepts_a_pending_record_that_names_the_exact_sample(self):
        live, source, audio_sha = self.live_with_audio()
        mp3, preview_json, sha = self.clip(audio_sha)
        with self.assertRaisesMessage(CommandError, "preview_sha256"):
            self.stage_preview(mp3, preview_json, self.evidence(source, audio_sha, tag="preview-nohash", **PENDING))
        self.assert_no_clone(live)
        staged = self.stage_preview(mp3, preview_json,
                                    self.evidence(source, audio_sha, tag="preview-pending", preview_sha256=sha, **PENDING))
        draft = Revision.objects.get(pk=staged["revision_id"])
        clearance = draft.validation_evidence["publication_clearance"]
        self.assertEqual((clearance["basis"], clearance["no_person_approval"]),
                         (f"{NO_PERSON}_audio_preview", ["audio", "reader"]))
        right = draft.rights.get(format="audio", action="preview")
        self.assertEqual(json.loads(right.evidence)["basis"], NO_PERSON_NOTE)

    def test_stage_preview_refuses_overlong_oversize_and_misstated_clips(self):
        from unittest.mock import patch
        import operations.management.commands.attach_audiovisual_audio as command
        live, source, audio_sha = self.live_with_audio()
        mp3, preview_json, sha = self.clip(audio_sha, seconds=121, kbps=48, tag="long")
        with self.assertRaisesMessage(CommandError, "120000 ms"):
            self.stage_preview(mp3, preview_json, self.evidence(source, audio_sha, tag="long", preview_sha256=sha))
        mp3, preview_json, sha = self.clip(audio_sha, tag="big")
        evidence = self.evidence(source, audio_sha, tag="big", preview_sha256=sha)
        with patch.object(command, "MAX_PREVIEW_BYTES", 1024), self.assertRaisesMessage(CommandError, "1024 bytes"):
            self.stage_preview(mp3, preview_json, evidence)
        # 64 kbps mono is the audiobook rendition (measure_mp3 accepts it); any other rate is refused.
        mp3, preview_json, sha = self.clip(audio_sha, tag="kbps", kbps=128)
        with self.assertRaisesMessage(CommandError, "EXACT_MEASURED_48_96_OR_64_MONO_KBPS_MP3_REQUIRED"):
            self.stage_preview(mp3, preview_json, self.evidence(source, audio_sha, tag="kbps", preview_sha256=sha))
        mp3, preview_json, sha = self.clip(audio_sha, tag="misstated", duration_ms=1)
        with self.assertRaisesMessage(CommandError, "preview.json differs"):
            self.stage_preview(mp3, preview_json, self.evidence(source, audio_sha, tag="misstated", preview_sha256=sha))
        mp3, preview_json, sha = self.clip(audio_sha, tag="unsourced", source_mp3_sha256="c" * 64)
        with self.assertRaisesMessage(CommandError, "source_mp3_sha256"):
            self.stage_preview(mp3, preview_json, self.evidence(source, audio_sha, tag="unsourced", preview_sha256=sha))
        self.assert_no_clone(live)

    def test_stage_preview_requires_live_chapter_audio(self):
        live = self.publish_bicharak()
        source = self.export()
        mp3, preview_json, sha = self.clip("a" * 64)
        with self.assertRaisesMessage(CommandError, "chapter audio"):
            self.stage_preview(mp3, preview_json, self.evidence(source, "a" * 64, preview_sha256=sha))
        self.assert_no_clone(live)

    def test_publish_preview_after_browser_report_serves_the_sample_page(self):
        old, audio_sha, sha, args, staged = self.preview_staged()
        with self.assertRaisesMessage(CommandError, "audio_preview"):
            self.publish(self.browser(staged["content_sha256"], tag="noscope"))
        self.assertEqual(Edition.objects.get(slug="bicharak").live_revision_id, old.id)
        result = self.publish(self.browser(staged["content_sha256"], checks={"audio_playback": True, "audio_preview": True}, tag="preview"))
        live = Edition.objects.get(slug="bicharak").live_revision
        self.assertEqual((result["status"], str(live.id), live.state), ("published", staged["revision_id"], "live"))
        self.assertEqual(Revision.objects.get(pk=old.id).state, "retired")
        report = validate_revision(live, prepared=prepare_revision_validation(live.id))
        checks = {c["code"]: c["status"] for c in report["checks"]}
        self.assertEqual(report["status"], "pass", checks)
        self.assertEqual((checks["audio_preview"], checks["timing_map"], checks["publication_regions"]), ("pass", "pass", "pass"))
        chapter = Asset.objects.get(revision=live, kind="audio_chapter")
        self.assertEqual(chapter.sha256, audio_sha)
        self.assertTrue(TimingMap.objects.filter(revision=live, asset=chapter).exists())
        sample = Asset.objects.get(revision=live, kind="preview_audio")
        with override_settings(FEATURES={**settings.FEATURES, "audio": True}):
            legacy = self.client.get(f"/en/listen/{live.edition_id}/preview/")
            self.assertEqual(legacy.status_code, 302)
            self.assertEqual(legacy["Location"], f"/en/play/{live.edition_id}/preview/")
            response = self.client.get(legacy["Location"])
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.context["bootstrap"]["preview"]["asset_id"], str(sample.id))
            self.assertEqual(response.context["bootstrap"]["preview"]["sha256"], sha)
            self.assertNotContains(response, chapter.storage_key)
        # Reruns report the live sample and create nothing new.
        revisions, assets = Revision.objects.count(), Asset.objects.count()
        self.assertEqual(self.stage_preview(*args)["status"], "already_live")
        self.assertEqual(self.publish(self.browser(staged["content_sha256"], tag="again"))["status"], "already_live")
        self.assertEqual((Revision.objects.count(), Asset.objects.count()), (revisions, assets))
