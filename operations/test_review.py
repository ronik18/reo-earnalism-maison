"""The social post queue. A post that passes every automatic check is approved as soon as it is queued (owner
instruction of 23 December 2026: there is no review page); a post that fails one stays pending and is never uploaded."""
import hashlib
import json
import tempfile
from datetime import datetime, timezone as dt_timezone
from io import StringIO
from pathlib import Path
from unittest.mock import patch

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import TestCase, override_settings
from django.urls import NoReverseMatch, reverse
from django.utils import timezone

from core.api import DomainError
from core.models import AuditEvent
from operations import review
from operations.models import ReviewItem

User = get_user_model()

PASSWORD = 'pw-Test-12345-Review'


def login(client, user):
    if user.is_staff:
        path, data = '/admin/login/', {'username': user.email, 'next': '/admin/'}
    else:
        path, data = '/en/sign-in/', {'email': user.email, 'return_to': '/en/vault/'}
    client.get(path)
    data.update(password=PASSWORD, password_purpose_consent='on', password_purpose_version='password-account-v1')
    if settings.CSRF_COOKIE_NAME in client.cookies:
        data['csrfmiddlewaretoken'] = client.cookies[settings.CSRF_COOKIE_NAME].value
    assert client.post(path, data).status_code in (200, 302)


PROBE = lambda _: dict(width=1080, height=1920, duration_seconds=30, codec='h264')
REAL_PREPARE = review.prepare


def write_bundle(base, name, video=b'bound-video-payload', title='Exact title'):
    """A minimal production bundle under `base` (inside BASE_DIR); returns (manifest_rel, asset_root_rel)."""
    assets = base / 'assets' / name
    assets.mkdir(parents=True, exist_ok=True)
    (assets / 'film').write_bytes(video)
    manifest = dict(schema='earnalism.production_bundle.v1', project_id=name, private=True,
        content=dict(text_sha256='a' * 64, language='en', voice_profile='en_tisha'),
        assets=[dict(id='film', path='film', bytes=len(video), sha256=hashlib.sha256(video).hexdigest(),
                     role='video', content_type='video/mp4')], evidence=dict(qa=[], rights=[]),
        social=[dict(platform='youtube', account_id='account1', video_asset_id='film', title=title,
                     description='Exact description', made_for_kids=False)])
    path = base / 'bundle' / (name + '.json')
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(manifest))
    root = Path(settings.BASE_DIR)
    return str(path.relative_to(root)), str(assets.relative_to(root))


def post_summary(base, post_id, edition='a', **overrides):
    manifest, assets = write_bundle(base, post_id)
    summary = {'edition_slug': edition, 'bundle_manifest': manifest, 'asset_root': assets,
               'destination_key': 'youtube:account1', 'account_id': 'account1', 'post_id': post_id,
               'cover_sha256': 'c' * 64, 'exact_words': True, 'ai': False, 'ai_labelled': False, 'claims': [],
               'sponsored': False}
    summary.update(overrides)
    return summary


def candidate(summary):
    return review.post_candidate_sha256(summary)


def make_live_edition(slug='a', live=True):
    from library.models import Edition, Revision, Work
    work = Work.objects.create(slug=f'work-{slug}', title='T', creators=['A'])
    edition = Edition.objects.create(work=work, slug=slug, locale='bn')
    revision = Revision.objects.create(edition=edition, title='T', content_sha256='b' * 64,
                                       state='live' if live else 'draft', published_at=timezone.now() if live else None)
    if live:
        edition.live_revision = revision
        edition.save(update_fields=['live_revision'])
    return edition


def make_user(email, *, staff=True, verified=True):
    return User.objects.create_user(email, PASSWORD, is_staff=staff, is_verified=verified)


class BundleCase(TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(dir=settings.BASE_DIR, prefix='.review-test-')
        self.addCleanup(self.tmp.cleanup)
        self.base = Path(self.tmp.name)
        patcher = patch.object(review, 'prepare', lambda m, r: REAL_PREPARE(m, r, probe=PROBE))
        patcher.start()
        self.addCleanup(patcher.stop)

    def post(self, post_id='p1', **summary):
        base = post_summary(self.base, post_id, **summary)
        return review.queue('post', f'social/{base["edition_slug"]}/{post_id}', candidate(base), base)


class PostQueueTests(BundleCase):
    def test_a_post_that_passes_every_check_is_approved_at_once(self):
        make_live_edition('a')
        for value in (None, datetime(2099, 1, 1, tzinfo=dt_timezone.utc)):  # the old standing-permission setting
            with self.subTest(value), override_settings(MAISON_REVIEW_STANDING_FROM=value):
                item = self.post(f'p{value is None:d}')
                self.assertEqual((item.status, item.standing), ('approved', True))
                self.assertIsNone(item.decided_by)  # no person approved it
                self.assertIsNotNone(item.decided_at)
                self.assertEqual(review.auto_checks(item), [])
        self.assertEqual(AuditEvent.objects.filter(action='review.decided', actor=None).count(), 2)

    def test_no_book_clearance_item_or_known_author_is_needed(self):
        make_live_edition('a')
        item = self.post('p1', new_author=True)  # a new author no longer waits for anyone
        self.assertEqual(item.status, 'approved')
        self.assertFalse(ReviewItem.objects.exclude(kind='post').exists())

    def test_a_post_that_fails_a_check_stays_pending(self):
        make_live_edition('a')
        cases = [('p2', {'cover_sha256': ''}, 'NO_OWNER_COVER'), ('p3', {'exact_words': False}, 'NOT_EXACT_WORDS'),
                 ('p4', {'ai': True}, 'AI_NOT_LABELLED'), ('p5', {'claims': ['best']}, 'HAS_CLAIMS'),
                 ('p6', {'sponsored': True}, 'SPONSORED')]
        for post_id, extra, code in cases:
            with self.subTest(code):
                item = self.post(post_id, **extra)
                self.assertEqual((item.status, item.standing, item.decided_at), ('pending', False, None))
                self.assertEqual(review.auto_checks(item), [code])
        self.assertEqual(self.post('p7', ai=True, ai_labelled=True).status, 'approved')
        self.assertEqual(AuditEvent.objects.filter(action='review.decided').count(), 1)

    def test_an_edition_that_is_not_live_holds_the_post_until_it_is_queued_again(self):
        item = self.post('p1')
        self.assertEqual((item.status, review.auto_checks(item)), ('pending', ['EDITION_NOT_LIVE']))
        make_live_edition('draft-only', live=False)
        self.assertEqual(review.auto_checks(self.post('p2', edition='draft-only')), ['EDITION_NOT_LIVE'])
        make_live_edition('a')
        again = self.post('p1')
        self.assertEqual((again.pk, again.status, again.standing), (item.pk, 'approved', True))

    def test_queueing_a_held_post_again_checks_the_new_summary(self):
        make_live_edition('a')
        held = self.post('p1', cover_sha256='')
        self.assertEqual(held.status, 'pending')
        again = self.post('p1')  # the same bundle, now with the owner's cover
        self.assertEqual((again.pk, again.status, again.summary['cover_sha256']), (held.pk, 'approved', 'c' * 64))

    def test_a_missing_flag_never_passes(self):
        make_live_edition('a')
        for drop, code in (('ai', 'AI_NOT_LABELLED'), ('claims', 'HAS_CLAIMS'), ('exact_words', 'NOT_EXACT_WORDS'),
                           ('sponsored', 'SPONSORED'), ('cover_sha256', 'NO_OWNER_COVER')):
            summary = post_summary(self.base, 'x-' + drop)
            summary.pop(drop)
            with self.assertRaises(DomainError) as ctx:  # queue refuses an incomplete summary outright
                review.queue('post', f'social/a/x-{drop}', candidate(summary), summary)
            self.assertEqual(ctx.exception.code, 'REVIEW_SUMMARY_INVALID', drop)
            self.assertEqual(review.auto_checks(ReviewItem(kind='post', summary=summary)), [code])  # e.g. a hand-made row

    def test_queue_is_idempotent_and_never_approves_a_rejected_post(self):
        item = self.post('p1')
        ReviewItem.objects.filter(pk=item.pk).update(status='rejected')
        make_live_edition('a')
        again = self.post('p1')
        self.assertEqual((again.pk, again.status, ReviewItem.objects.count()), (item.pk, 'rejected', 1))

    def test_requeue_with_new_hash_supersedes_old_pending(self):
        old = self.post('p1')
        summary = post_summary(self.base, 'p1')
        write_bundle(self.base, 'p1', title='A different title')
        new = review.queue('post', 'social/a/p1', candidate(summary), summary)
        old.refresh_from_db()
        self.assertNotEqual(old.pk, new.pk)
        self.assertEqual((old.status, old.decision_note, old.decided_by), ('rejected', 'superseded', None))
        self.assertEqual(new.status, 'pending')
        self.assertEqual(AuditEvent.objects.filter(action='review.decided', entity_id=str(old.pk), actor=None).count(), 1)

    def test_a_remade_post_supersedes_the_approved_one_that_was_not_uploaded(self):
        make_live_edition('a')
        unsent = self.post('p1')
        sent = self.post('p2')
        ReviewItem.objects.filter(pk=sent.pk).update(summary={**sent.summary, 'receipt': {'video_id': 'v1'}})
        for post_id in ('p1', 'p2'):
            summary = post_summary(self.base, post_id)
            write_bundle(self.base, post_id, title='A different title')
            self.assertEqual(review.queue('post', f'social/a/{post_id}', candidate(summary), summary).status, 'approved')
        unsent.refresh_from_db()
        sent.refresh_from_db()
        self.assertEqual((unsent.status, unsent.decision_note), ('rejected', 'superseded'))
        self.assertEqual(sent.status, 'approved')  # the record of an upload that happened stays

    def test_only_posts_are_queued(self):
        for kind in ('clearance', 'cover', 'edition'):
            with self.assertRaises(ValueError):
                review.queue(kind, 'docs/evidence/x.json', '0' * 64, {})
        self.assertFalse(ReviewItem.objects.exists())

    def test_weekly_report_marks_automatic_approvals(self):
        make_live_edition('a')
        automatic = self.post('p1')
        history = ReviewItem.objects.create(kind='clearance', ref='docs/evidence/old.json', sha256='0' * 64,
                                            summary={}, status='approved')  # decided on the page before 23 December
        when = datetime(2026, 11, 24, 10, tzinfo=dt_timezone.utc)  # ISO week 2026-W48
        ReviewItem.objects.filter(pk__in=[history.pk, automatic.pk]).update(decided_at=when)
        out = StringIO()
        call_command('review_report', week='2026-W48', stdout=out)
        lines = out.getvalue().strip().splitlines()
        self.assertEqual(len(lines), 2)
        self.assertTrue(any('social/a/p1' in line and 'approved' in line and 'standing' in line for line in lines))
        self.assertTrue(any(history.ref in line and 'standing' not in line for line in lines))
        out = StringIO()
        call_command('review_report', week='2026-W47', stdout=out)
        self.assertEqual(out.getvalue().strip(), '')


class PostBindingTests(BundleCase):
    """A queued post binds the exact prepared bundle (candidate_sha256) and one summary schema."""

    def test_post_sha256_must_be_the_prepared_candidate(self):
        summary = post_summary(self.base, 'b1')
        for sha in (hashlib.sha256(b'b1').hexdigest(), '0' * 64):
            with self.assertRaises(DomainError) as ctx:
                review.queue('post', 'social/a/b1', sha, summary)
            self.assertEqual(ctx.exception.code, 'REVIEW_HASH_INVALID')
        item = review.queue('post', 'social/a/b1', candidate(summary), summary)
        root = Path(settings.BASE_DIR)
        self.assertEqual(item.sha256, REAL_PREPARE(json.loads((root / summary['bundle_manifest']).read_text()),
                                                   root / summary['asset_root'], probe=PROBE)['candidate_sha256'])

    def test_post_summary_schema_is_required(self):
        good = post_summary(self.base, 'b2')
        sha = candidate(good)
        for key, value in [('edition_slug', None), ('account_id', ''), ('post_id', 3), ('cover_sha256', None),
                           ('exact_words', 'yes'), ('ai', None), ('ai_labelled', 1), ('claims', 'none'),
                           ('sponsored', None), ('destination_key', None)]:
            summary = dict(good)
            if value is None:
                summary.pop(key)
            else:
                summary[key] = value
            with self.assertRaises(DomainError) as ctx:
                review.queue('post', 'social/a/b2', sha, summary)
            self.assertEqual(ctx.exception.code, 'REVIEW_SUMMARY_INVALID', key)
            self.assertIn(key, ctx.exception.details['fields'])
        for key, value in [('bundle_manifest', '/etc/passwd'), ('asset_root', '../../outside')]:
            with self.assertRaises(DomainError) as ctx:
                review.queue('post', 'social/a/b2', sha, dict(good, **{key: value}))
            self.assertEqual(ctx.exception.code, 'REVIEW_REF_INVALID', key)
        with self.assertRaises(DomainError) as ctx:
            review.queue('post', 'social/other/b2', sha, good)
        self.assertEqual(ctx.exception.code, 'REVIEW_REF_INVALID')
        self.assertFalse(ReviewItem.objects.exists())

    def test_a_changed_bundle_cannot_be_queued_under_its_old_hash(self):
        make_live_edition('a')
        summary = post_summary(self.base, 'b3')
        old_sha = candidate(summary)
        write_bundle(self.base, 'b3', video=b'another-video')
        with self.assertRaises(DomainError) as ctx:
            review.queue('post', 'social/a/b3', old_sha, summary)
        self.assertEqual(ctx.exception.code, 'REVIEW_HASH_INVALID')
        self.assertFalse(ReviewItem.objects.exists())


class ReviewPageRemovedTests(TestCase):
    """The review page is gone (owner instruction of 23 December 2026)."""

    def test_the_page_and_its_cover_route_answer_404(self):
        item = ReviewItem.objects.create(kind='cover', ref='x/cover_provenance.json', sha256='0' * 64, summary={})
        paths = ('/en/staff/review/', f'/en/staff/review/{item.pk}/cover/front.jpg')
        for signed_in in (False, True):
            if signed_in:
                login(self.client, make_user('owner@example.test'))
            for path in paths:
                self.assertEqual(self.client.get(path).status_code, 404, (signed_in, path))
                self.assertEqual(self.client.post(path, {'item': [str(item.pk)], 'decision': 'approved'}).status_code, 404)
        item.refresh_from_db()
        self.assertEqual(item.status, 'pending')
        for name, args in (('web:staff-review', ['en']), ('web:staff-review-cover', ['en', item.pk, 'front'])):
            with self.assertRaises(NoReverseMatch):
                reverse(name, args=args)
