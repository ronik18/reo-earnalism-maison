import json
import tempfile
from io import StringIO
from pathlib import Path

from django.core.management import call_command
from django.test import TestCase, override_settings

from operations.models import ReviewItem


def run(*args):
    out = StringIO()
    call_command('queue_intake_packets', *args, stdout=out)
    return out.getvalue()


class QueueIntakePacketsTests(TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        override = override_settings(BASE_DIR=self.root)
        override.enable()
        self.addCleanup(override.disable)

    def packet(self, slug, status='DRAFT_PENDING_OWNER_APPROVAL', translation=False):
        folder = self.root / 'library' / 'intake' / slug
        folder.mkdir(parents=True)
        (folder / 'manifest.json').write_text(json.dumps({'edition': {'slug': slug, 'title': f'Title {slug}'}}))
        (folder / 'source.json').write_text('{}')
        (folder / 'cover_provenance.json').write_text('{"status": "x"}')
        if translation:
            (folder / 'translation.json').write_text('{"translated_from": "a"}')
        evidence = self.root / 'docs' / 'evidence'
        evidence.mkdir(parents=True, exist_ok=True)
        approved = status == 'OWNER_APPROVED'
        (evidence / f'publication-clearance-{slug}-draft.json').write_text(json.dumps(
            {'status': status, 'approval': {'approved': approved, 'still_required': [] if approved else ['x']}}))
        return folder

    def test_queues_clearance_and_cover_once(self):
        self.packet('book')
        self.assertEqual(run().count(' queued'), 2)
        self.assertEqual(ReviewItem.objects.count(), 2)
        item = ReviewItem.objects.get(kind='clearance')
        self.assertEqual(item.summary, {'edition_slug': 'book', 'title': 'Title book'})
        self.assertEqual(item.ref, 'docs/evidence/publication-clearance-book-draft.json')
        self.assertEqual(run().count('already queued'), 2)
        self.assertEqual(ReviewItem.objects.count(), 2)

    def test_skips_in_file_owner_approved_clearance(self):
        self.packet('book', status='OWNER_APPROVED')
        out = run()
        self.assertIn('already owner-approved', out)
        self.assertIn('skipped: clearance approved in file', out)
        self.assertEqual(list(ReviewItem.objects.values_list('kind', flat=True)), [])

    def test_missing_draft_names_the_clearance_file_the_manifest_cites(self):
        folder = self.packet('book')
        (self.root / 'docs' / 'evidence' / 'publication-clearance-book-draft.json').unlink()
        (folder / 'manifest.json').write_text(json.dumps({'edition': {'slug': 'book'}, 'provenance': {'rights_evidence_refs': [
            'other:x.json', 'reo-earnalism-maison:docs/evidence/publication-clearance-20261123.json']}}))
        out = run()
        self.assertIn('manifest cites reo-earnalism-maison:docs/evidence/publication-clearance-20261123.json', out)
        self.assertNotIn('no draft record)', out.replace('no draft record;', ''))

    def test_review_exposes_public_file_sha256(self):
        from operations import review
        self.packet('book')
        ref = 'library/intake/book/cover_provenance.json'
        self.assertEqual(review.file_sha256(ref), review._file_sha256(ref))
        self.assertIsNone(review.file_sha256('library/intake/book/missing.json'))

    def test_translation_queues_edition_items(self):
        self.packet('book-en', translation=True)
        run()
        self.assertEqual(sorted(ReviewItem.objects.values_list('kind', flat=True)), ['clearance', 'cover', 'edition', 'edition'])

    def test_live_translation_edition_files_are_informational_and_not_queued(self):
        from library.models import Edition, Revision, Work
        self.packet('book-en', translation=True)
        work = Work.objects.create(slug='w-book', title='Work', creators=['a'], house='golpo')
        edition = Edition.objects.create(work=work, slug='book-en', locale='en')
        revision = Revision.objects.create(edition=edition, title='Book', content_sha256='')
        Revision.objects.filter(pk=revision.pk).update(state='live')
        Edition.objects.filter(pk=edition.pk).update(live_revision=revision)
        out = run()
        self.assertIn('edition files skipped (informational: the edition is already live)', out)
        self.assertEqual(sorted(ReviewItem.objects.values_list('kind', flat=True)), ['clearance', 'cover'])

    def test_changed_file_supersedes_pending(self):
        folder = self.packet('book')
        run()
        (folder / 'cover_provenance.json').write_text('{"status": "changed"}')
        run()
        self.assertEqual(ReviewItem.objects.filter(kind='cover', status='pending').count(), 1)
        self.assertEqual(ReviewItem.objects.filter(kind='cover', status='rejected', decision_note='superseded').count(), 1)

    def test_dry_run_writes_nothing_and_slug_filter(self):
        self.packet('one')
        self.packet('two')
        self.assertIn('would queue', run('--dry-run'))
        self.assertEqual(ReviewItem.objects.count(), 0)
        run('--slug', 'two')
        self.assertEqual({i.summary['edition_slug'] for i in ReviewItem.objects.all()}, {'two'})

    # --- audio clearance records (Monday page, D8) ---------------------------------------------------
    def audio_record(self, slug, name=None, **override):
        evidence = self.root / 'docs' / 'evidence'
        evidence.mkdir(parents=True, exist_ok=True)
        doc = {'schema': 'earnalism.audiovisual-clearance-evidence.v1', 'edition_slug': slug,
               'status': 'DRAFT_PENDING_OWNER_APPROVAL', 'owner_approval': None, 'audio_sha256': ['a' * 64],
               'formats': ['reader', 'audio'], 'dry_narration': True,
               'narration_only_release': {'jobs': [{'job_id': 'narration-1', 'score': 92.8, 'takes_set_sha256': 'c' * 12 + 'd' * 52}]}}
        doc.update(override)
        path = evidence / (name or f'audiovisual-clearance-{slug}-20261130.json')
        path.write_text(json.dumps(doc))
        return path

    def audio_bundle(self, slug, sha='a' * 64, duration_ms=1745112):
        bundle = self.root / 'production' / 'audiovisual' / slug / 'maison' / 'bundle'
        bundle.mkdir(parents=True)
        (bundle / 'timing.json').write_text(json.dumps({'units': [], 'provenance': {'units': {'u1': {
            'mp3_sha256': sha, 'mp3_duration_ms': duration_ms}}}}))

    def test_queues_pending_audio_clearance_records(self):
        self.packet('apad')
        (self.root / 'library' / 'intake' / 'apad' / 'manifest.json').write_text(
            json.dumps({'edition': {'slug': 'apad', 'title': 'আপদ'}}, ensure_ascii=False))
        self.audio_bundle('apad')
        self.audio_record('apad')
        self.audio_record('didi')  # no bundle on file: queued, but the line states no duration
        out = run()
        self.assertIn('apad: clearance docs/evidence/audiovisual-clearance-apad-20261130.json queued', out)
        item = ReviewItem.objects.get(ref='docs/evidence/audiovisual-clearance-apad-20261130.json')
        self.assertEqual((item.kind, item.status), ('clearance', 'pending'))
        self.assertEqual(item.summary, {'edition_slug': 'apad', 'title':
            'আপদ: Listen, narration only (no background score), 29:05, score 92.8, takes cccccccccccc'})
        from operations import review
        self.assertEqual(item.sha256, review.file_sha256(item.ref))
        other = ReviewItem.objects.get(ref='docs/evidence/audiovisual-clearance-didi-20261130.json')
        self.assertEqual(other.summary['title'],
                         'didi: Listen, narration only (no background score), duration not on file, score 92.8, takes cccccccccccc')
        self.assertIn('already queued', run())
        self.assertEqual(ReviewItem.objects.filter(ref__contains='audiovisual-clearance').count(), 2)
        # --slug narrows the audio records too.
        ReviewItem.objects.all().delete()
        run('--slug', 'apad')
        self.assertEqual(set(ReviewItem.objects.filter(ref__contains='audiovisual').values_list('summary__edition_slug', flat=True)), {'apad'})

    def test_skips_approved_or_non_pending_audio_records(self):
        self.audio_record('a1', status='OWNER_APPROVED', owner_approval={'by': 'owner', 'at': '2026-11-28'})
        self.audio_record('a2', status='DRAFT_NOT_APPROVED: complete it')
        self.audio_record('a3', owner_approval={'by': 'someone', 'at': '2026-11-30'})
        self.audio_record('a4', schema='other.v1')
        self.audio_record('a5', name='audiovisual-clearance-other-slug-20261130.json')  # file name names another edition
        self.audio_record('a6', name='audiovisual-clearance-20261130.json')
        out = run('--dry-run') + run()
        self.assertEqual(ReviewItem.objects.count(), 0)
        for slug in ('a1', 'a2', 'a3', 'a4'):
            self.assertIn(f'{slug}: audio clearance audiovisual-clearance-{slug}-20261130.json skipped (not pending owner approval)', out)
        self.assertNotIn('would queue', out)

    def test_skips_film_records(self):
        self.audio_record('bicharak', name='audiovisual-clearance-bicharak-film-20261130.json', formats=['reader', 'video'])
        self.audio_record('b2', name='audiovisual-clearance-b2-film-20261130.json', kind='film')
        self.audio_record('b3', formats=['reader', 'audio', 'video'])
        out = run()
        self.assertEqual(ReviewItem.objects.count(), 0)
        self.assertIn('bicharak: audiovisual-clearance-bicharak-film-20261130.json skipped (not an audio record)', out)
        self.assertIn('b2: audiovisual-clearance-b2-film-20261130.json skipped (not an audio record)', out)
        self.assertIn('b3: audiovisual-clearance-b3-20261130.json skipped (not an audio record)', out)

    def test_label_comes_from_the_record(self):
        self.audio_record('scored', dry_narration=False)
        self.audio_record('norelease', narration_only_release=None)
        self.audio_record('dry')
        run()
        titles = {i.summary['edition_slug']: i.summary['title'] for i in ReviewItem.objects.all()}
        self.assertEqual(titles['scored'], 'scored: Listen audio, duration not on file, score 92.8, takes cccccccccccc')
        self.assertEqual(titles['norelease'], 'norelease: Listen audio, duration not on file, score ?, takes ?')
        self.assertEqual(titles['dry'],
                         'dry: Listen, narration only (no background score), duration not on file, score 92.8, takes cccccccccccc')
