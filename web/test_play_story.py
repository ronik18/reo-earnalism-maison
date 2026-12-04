"""Play story (Film | Audio only): one /play/ view, one readiness rule, redirects from /listen/ and /watch/.

Spec docs/superpowers/specs/2026-11-30-play-story-design.md sections 3 to 5 and the owner answers.
"""
import hashlib
import re
import uuid
from datetime import timedelta
from unittest import mock
from urllib.parse import parse_qs, parse_qsl, urlsplit

from django.conf import settings
from django.test import TestCase, override_settings
from django.utils import timezone

from library import storage, test_media_providers as fixtures
from library.models import Asset, Rights, Unit

PASSWORD = 'Test-Only-Password-47'


def sign_in(client, user, password=PASSWORD):
    response = client.post('/en/sign-in/', {'email': user.email, 'password': password, 'password_purpose_consent': 'on',
                                            'password_purpose_version': 'password-account-v1'})
    assert response.status_code == 302, response.status_code


class PlayFixture:
    """The measured-audio fixture (text and audio), optionally with r2 films on the same revision, then published."""
    with_film = False
    policy = None

    def setUp(self):
        fixtures.MeasuredAudioTests.setUp(self)
        self.revision.access_policy = dict(self.policy or {'reader': 'free', 'audio': 'free'})
        if self.with_film:
            self.add_film()
        self.before_publish()
        self.revision.save()
        self.revision.state = 'live'; self.revision.published_at = timezone.now(); self.revision.save()
        self.edition = self.revision.edition
        self.edition.live_revision = self.revision; self.edition.save()
        self.path = f'/en/play/{self.edition.pk}/'
        override = override_settings(VIDEO_PROVIDER='r2', FEATURES={**settings.FEATURES, 'audio': True, 'video': True})
        override.enable(); self.addCleanup(override.disable)
        sign_in(self.client, self.user)

    def before_publish(self):
        """Content changes go here: a live revision is frozen."""

    def add_film(self):
        rev = self.revision
        rev.access_policy.setdefault('video', 'free')
        self.unit.duration_ms = 6000; self.unit.save()
        self.second = Unit.objects.create(revision=rev, title='Original fixture chapter 2', ordinal=2, duration_ms=6000)
        key = lambda: f'revisions/{rev.id}/{uuid.uuid4().hex}'
        self.film = Asset.objects.create(revision=rev, unit=self.unit, kind='video', provider='r2', state='ready', storage_key=key(), sha256='b'*64, bytes=100, content_type='video/mp4', duration_ms=9000)
        self.film2 = Asset.objects.create(revision=rev, unit=self.second, kind='video', provider='r2', state='ready', storage_key=key(), sha256='c'*64, bytes=100, content_type='video/mp4', duration_ms=6000)
        Asset.objects.create(revision=rev, unit=self.unit, kind='video_captions', provider='r2', state='ready', storage_key=key(), sha256='d'*64, bytes=10, content_type='text/vtt')
        Rights.objects.create(revision=rev, format='video', action='read', territories=['IN'], starts_at=timezone.now()-timedelta(days=1), ends_at=timezone.now()+timedelta(days=1), approved=True, test_only=True, evidence='Synthetic UI fixture only')

    def get(self, path=None, **query):
        return self.client.get(path or self.path, query)

    def boot(self, path=None, **query):
        response = self.get(path, **query)
        self.assertEqual(response.status_code, 200, response.content[:400])
        return response.context['bootstrap']

    def prefs(self):
        from accounts.models import Preferences
        return Preferences.objects.get_or_create(user=self.user)[0]


class AudioOnlyPlayTests(PlayFixture, TestCase):
    def test_story_modes_ready_matches_title_rule(self):
        from library.services import edition_detail
        from web.views import story_modes_ready
        self.assertEqual(story_modes_ready(edition_detail(self.edition.pk, territory='IN', user=self.user)), (True, False))

    def test_audio_only_starts_in_audio_with_film_disabled(self):
        boot = self.boot()
        self.assertEqual(boot['initial_mode'], 'audio')
        self.assertIs(boot['modes']['film']['ready'], False)
        self.assertIs(boot['modes']['audio']['ready'], True)
        self.assertIsNone(boot['film'])
        self.assertEqual(boot['audio']['chapters'][0]['asset_id'], str(self.asset.id))

    def test_explicit_mode_ignored_when_not_ready(self):
        boot = self.boot(mode='film')
        self.assertEqual(boot['initial_mode'], 'audio')
        self.assertIsNone(boot['film'])

    def test_member_without_preferences_row_gets_the_player(self):
        from accounts.models import Preferences
        Preferences.objects.filter(user=self.user).delete()
        response = self.get()
        self.assertEqual(response.status_code, 200)
        boot = response.context['bootstrap']
        self.assertEqual(boot['initial_mode'], 'audio')
        self.assertEqual(boot['remembered_mode'], '')
        self.assertIs(boot['low_data'], False)
        row = Preferences.objects.get(user=self.user)
        self.assertEqual(boot['preferences_version'], row.version)

    def test_signed_out_play_redirects_to_sign_in_with_play_return(self):
        self.client.logout()
        response = self.client.get(f'{self.path}?unit_id={self.unit.id}')
        self.assertEqual(response.status_code, 302)
        target = urlsplit(response['Location'])
        self.assertEqual(target.path, '/en/sign-in/')
        self.assertEqual(parse_qs(target.query)['return_to'], [f'{self.path}?unit_id={self.unit.id}'])

    def test_deferred_region_is_unavailable(self):
        with mock.patch('web.views.trusted_territory', return_value='BR'):
            title = self.client.get(f'/en/titles/{self.edition.pk}/')
            played = self.get()
        self.assertEqual(played.status_code, title.status_code)
        self.assertEqual(played.context['error_key'], title.context['error_key'])
        self.assertNotIn('bootstrap', played.context)

    def test_series_resume_uses_play(self):
        from library.models import CatalogCollection, CatalogItem
        from reader.models import Progress
        series = CatalogCollection.objects.create(slug='play-story-series', title_en='Play story series', title_bn='Play story series', kind='series', house='series', published=True)
        CatalogItem.objects.create(collection=series, edition=self.edition, sort_order=1)
        Progress.objects.create(user=self.user, edition=self.edition, revision=self.revision, format='audio', last_operation_id=uuid.uuid4(),
                                location={'format': 'audio', 'unit_id': str(self.unit.id), 'position_ms': 1200})
        response = self.client.get(f'/en/series/{series.slug}/')
        self.assertEqual(response.status_code, 200)
        url = response.context['series_progress'][str(self.edition.pk)]['resume_url']
        self.assertTrue(url.startswith(f'/en/play/{self.edition.pk}/?'), url)
        query = parse_qs(urlsplit(url).query)
        self.assertEqual(query['mode'], ['audio'])
        self.assertEqual(query['unit_id'], [str(self.unit.id)])
        self.assertEqual(query['position_ms'], ['1200'])

    def test_play_pages_are_noindex(self):
        self.assertRegex(self.get().content.decode(), r'<meta name="robots" content="noindex')

    def test_play_page_has_a_single_back_link(self):
        html = self.get().content.decode()
        self.assertEqual(len(re.findall(r'class="room-back"', html)), 1)
        main = html.split("<main", 1)[1].split("</main>", 1)[0]
        self.assertNotIn(">Back<", main)

    def test_play_shell_loads_the_story_island(self):
        html = self.get().content.decode()
        self.assertIn('<div id="story-island"><p class="eyebrow">Play story</p>', html)
        self.assertIn(f'<h1 lang="{self.edition.locale}">', html)
        self.assertIn('id="story-bootstrap"', html)
        self.assertNotIn('class="pass-panel"', html)
        self.assertEqual(html.count('id="story-bootstrap"'), 1)
        dist_scripts = re.findall(r'<script[^>]+src="([^"]*/maison/dist/[^"]+)"', html)
        story = [src for src in dist_scripts if re.search(r'/story(-[A-Z0-9]+)?\.js', src)]
        self.assertEqual(len(story), 1, dist_scripts)
        self.assertRegex(html, r'<script type="module"[^>]+src="[^"]*/maison/dist/story[^"]*"')
        # The island script comes after the bootstrap it reads.
        self.assertLess(html.index('id="story-bootstrap"'), html.index(story[0]))


@override_settings(FREE_ACCESS_ENABLED=False)
class NoPassPlayTests(PlayFixture, TestCase):
    policy = {'reader': 'free', 'audio': 'paid'}

    def setUp(self):
        super().setUp()
        self.user.is_staff = False; self.user.is_superuser = False; self.user.save()

    def test_no_pass_shows_pass_panel(self):
        response = self.get()
        self.assertEqual(response.status_code, 200)
        boot = response.context['bootstrap']
        self.assertIs(boot['modes']['audio']['ready'], True)
        self.assertIs(boot['modes']['audio']['entitled'], False)
        self.assertEqual(boot['modes']['audio']['reason'], 'entitlement_required')
        self.assertIsNone(boot['audio'])
        pass_url = urlsplit(boot['pass_url'])
        self.assertEqual(pass_url.path, '/en/pass/')
        self.assertEqual(parse_qs(pass_url.query)['return_to'], [self.path])
        self.assertEqual(response.context['pass_panel']['pass_url'], boot['pass_url'])
        html = response.content.decode()
        panel = html.split('<section class="pass-panel">', 1)[1].split('</section>', 1)[0]
        self.assertIn('Play story (audio) is part of the Pass.', panel)
        self.assertIn('See the Pass', panel)
        self.assertIn('class="button secondary"', panel)
        self.assertNotEqual(response.context.get('error_key'), 'not_authorized')


class FilmAndAudioPlayTests(PlayFixture, TestCase):
    with_film = True

    def test_story_modes_ready_matches_title_rule(self):
        from library.services import edition_detail
        from web.views import story_modes_ready
        edition = edition_detail(self.edition.pk, territory='IN', user=self.user)
        self.assertEqual(story_modes_ready(edition), (True, True))
        self.assertEqual(story_modes_ready({**edition, 'published_at': None}), (True, False))

    def test_film_and_audio_start_in_film(self):
        boot = self.boot()
        self.assertEqual(boot['initial_mode'], 'film')
        self.assertTrue(boot['modes']['film']['ready'] and boot['modes']['audio']['ready'])
        self.assertTrue(boot['modes']['film']['entitled'] and boot['modes']['audio']['entitled'])
        self.assertTrue(boot['film']['enabled'])
        self.assertIsNotNone(boot['audio'])
        self.assertIs(boot['explicit_mode'], False)

    def test_film_is_not_ready_when_video_feature_off(self):
        with override_settings(FEATURES={**settings.FEATURES, 'audio': True, 'video': False}):
            boot = self.boot()
        self.assertIs(boot['modes']['film']['ready'], False)
        self.assertIsNone(boot['film'])
        self.assertEqual(boot['initial_mode'], 'audio')

    @override_settings(VIDEO_PROVIDER='stream', STREAM_CUSTOMER_HOST='customer-fixture.cloudflarestream.com')
    def test_film_is_not_ready_with_other_provider(self):
        boot = self.boot()
        self.assertIs(boot['modes']['film']['ready'], False)
        self.assertIsNone(boot['film'])

    def test_film_unit_path_opens_that_part(self):
        boot = self.boot(f'/en/play/{self.edition.pk}/{self.second.id}/', mode='film')
        self.assertEqual(boot['film']['start_asset_id'], str(self.film2.id))
        self.assertNotEqual(boot['film']['start_asset_id'], str(self.film.id))
        self.assertEqual(boot['initial_mode'], 'film')

    def test_low_data_preference_starts_audio(self):
        prefs = self.prefs(); prefs.low_data_mode = True; prefs.save()
        boot = self.boot()
        self.assertEqual(boot['initial_mode'], 'audio')
        self.assertIs(boot['low_data'], True)
        # Coordinator ruling and spec 4.2 rule 3: low data wins over a link-supplied ?mode=film too.
        boot = self.boot(mode='film')
        self.assertEqual(boot['initial_mode'], 'audio')
        self.assertIs(boot['explicit_mode'], True)
        self.assertIsNotNone(boot['film'])  # the switch can still offer Film

    def test_save_data_header_starts_audio(self):
        response = self.client.get(self.path, {'mode': 'film'}, HTTP_SAVE_DATA='on')
        self.assertEqual(response.context['bootstrap']['initial_mode'], 'audio')
        self.assertIs(response.context['bootstrap']['low_data'], True)

    def test_explicit_mode_wins_over_remembered_choice(self):
        prefs = self.prefs(); prefs.play_mode = 'film'; prefs.save()
        boot = self.boot(mode='audio')
        self.assertEqual(boot['initial_mode'], 'audio')
        self.assertIs(boot['explicit_mode'], True)

    def test_remembered_choice_wins_over_default(self):
        prefs = self.prefs(); prefs.play_mode = 'audio'; prefs.save()
        boot = self.boot()
        self.assertEqual(boot['initial_mode'], 'audio')
        self.assertEqual(boot['remembered_mode'], 'audio')
        self.assertEqual(boot['preferences_version'], prefs.version)

    def test_malformed_unit_id_falls_back_to_the_first_part(self):
        for query in ({'unit_id': 'not-a-uuid', 'mode': 'film'}, {'asset': 'not-a-uuid', 'mode': 'film'}):
            with self.subTest(query=query):
                boot = self.boot(**query)
                self.assertTrue(boot['film']['enabled'])
                self.assertNotIn('start_asset_id', boot['film'])
                self.assertEqual(boot['film']['chapters'][0]['unit_id'], str(self.unit.id))
                self.assertNotIn('start_asset_id', boot['audio'])
        self.assertEqual(self.get(mode='film', limit=101).status_code, 422)

    def test_live_revision_without_published_at_gets_no_draft_film(self):
        from library.models import Revision
        Revision.objects.filter(pk=self.revision.pk).update(published_at=None)
        self.user.is_staff = False; self.user.is_superuser = False; self.user.save()
        prefs = self.prefs(); prefs.low_data_mode = True; prefs.save()
        boot = self.boot(mode='film')
        self.assertIsNone(boot['film'])
        self.assertIs(boot['modes']['film']['ready'], False)
        self.assertEqual(boot['initial_mode'], 'audio')

    def test_preferences_race_rereads_the_row(self):
        """Two tabs: this request misses the row, the other tab's insert lands first, so our insert hits the
        unique constraint (a real IntegrityError from PostgreSQL) and the page re-reads the row."""
        from accounts.models import Preferences
        row = self.prefs()
        real_filter = Preferences.objects.filter
        missed = []

        def first_read_misses(*args, **kwargs):
            if not missed and kwargs.get('user') == self.user:
                missed.append(True)
                return Preferences.objects.none()
            return real_filter(*args, **kwargs)

        with mock.patch.object(Preferences.objects, 'filter', side_effect=first_read_misses), \
                mock.patch.object(Preferences.objects, 'get_or_create', side_effect=AssertionError('use the race-safe read')):
            response = self.get()
        self.assertEqual(missed, [True])
        self.assertEqual(response.status_code, 200)
        self.assertEqual(Preferences.objects.filter(user=self.user).count(), 1)
        self.assertEqual(response.context['bootstrap']['preferences_version'], row.version)

    def test_legacy_watch_lands_in_film(self):
        response = self.client.get(f'/en/watch/{self.edition.pk}/', follow=True)
        self.assertEqual(response.redirect_chain[0][1], 302)
        self.assertEqual(response.context['bootstrap']['initial_mode'], 'film')


@override_settings(FREE_ACCESS_ENABLED=False)
class MixedEntitlementPlayTests(PlayFixture, TestCase):
    """Film paid without a Pass, audio free: the entitled mode plays, Film is disabled, and no Pass panel shows."""
    with_film = True
    policy = {'reader': 'free', 'audio': 'free', 'video': 'paid'}

    def setUp(self):
        super().setUp()
        self.user.is_staff = False; self.user.is_superuser = False; self.user.save()
        prefs = self.prefs(); prefs.play_mode = 'film'; prefs.save()

    def test_entitled_mode_plays_and_the_other_is_disabled(self):
        for query in ({}, {'mode': 'film'}):
            with self.subTest(query=query):
                response = self.get(**query)
                self.assertEqual(response.status_code, 200)
                boot = response.context['bootstrap']
                self.assertEqual(boot['initial_mode'], 'audio')
                self.assertEqual(boot['modes']['film'], {'ready': True, 'entitled': False, 'reason': 'entitlement_required'})
                self.assertEqual(boot['modes']['audio'], {'ready': True, 'entitled': True, 'reason': None})
                self.assertIsNone(boot['film'])
                self.assertIsNotNone(boot['audio'])
                self.assertIsNone(response.context['pass_panel'])
                self.assertNotIn('class="pass-panel"', response.content.decode())


@override_settings(FREE_ACCESS_ENABLED=False)
class FilmOnlyUnentitledTests(PlayFixture, TestCase):
    """Film is free (owner Q2): the Pass panel names audio, so a film-only title never shows it."""
    with_film = True
    policy = {'reader': 'free', 'audio': 'free', 'video': 'paid'}

    def setUp(self):
        super().setUp()
        self.user.is_staff = False; self.user.is_superuser = False; self.user.save()

    def test_film_only_title_never_shows_the_pass_panel(self):
        with override_settings(FEATURES={**settings.FEATURES, 'audio': False, 'video': True}):
            response = self.get()
        self.assertEqual(response.status_code, 403)
        self.assertEqual(response.context['error_key'], 'not_authorized')
        self.assertIsNone(response.context.get('pass_panel'))
        self.assertNotIn('class="pass-panel"', response.content.decode())


class InitialModeRuleTests(TestCase):
    def mode(self, **kw):
        from web.views import _initial_mode
        values = {'audio_ready': True, 'film_ready': True, 'requested': None, 'low_data': False, 'remembered': ''}
        return _initial_mode(**{**values, **kw})

    def test_order(self):
        self.assertEqual(self.mode(), 'film')
        self.assertEqual(self.mode(remembered='audio'), 'audio')
        self.assertEqual(self.mode(remembered='audio', requested='film'), 'film')
        self.assertEqual(self.mode(requested='film', low_data=True), 'audio')
        self.assertEqual(self.mode(remembered='film', low_data=True), 'audio')
        self.assertEqual(self.mode(film_ready=False, requested='film'), 'audio')
        self.assertEqual(self.mode(audio_ready=False, low_data=True), 'film')  # only one mode ready comes first
        self.assertEqual(self.mode(requested='sideways'), 'film')


@override_settings(VIDEO_PROVIDER='r2', LOCAL=True, STAFF_MFA_REQUIRED=False)
class DraftFilmPlayTests(TestCase):
    """attach_audiovisual_film stage: a film on a draft revision of an edition with no live revision."""

    def setUp(self):
        from django.contrib.auth import get_user_model
        from library.models import Edition, Revision, Work
        override = override_settings(FEATURES={**settings.FEATURES, 'audio': True, 'video': True})
        override.enable(); self.addCleanup(override.disable)
        work = Work.objects.create(slug='play-draft-'+uuid.uuid4().hex[:8], title='Draft film', house='golpo', creators=['A writer'])
        self.edition = Edition.objects.create(work=work, slug=work.slug, locale='en')
        rev = Revision.objects.create(edition=self.edition, title='Draft film', access_policy={'reader': 'free', 'video': 'free'})
        self.unit = Unit.objects.create(revision=rev, ordinal=1, title='Part 1', duration_ms=6000)
        self.film = Asset.objects.create(revision=rev, unit=self.unit, kind='video', provider='r2', state='ready', storage_key=f'revisions/{rev.id}/{uuid.uuid4().hex}', sha256='b'*64, bytes=100, content_type='video/mp4', duration_ms=6000)
        for fmt in ('reader', 'video'):
            Rights.objects.create(revision=rev, format=fmt, action='read', territories=['IN'], starts_at=timezone.now()-timedelta(days=1), ends_at=timezone.now()+timedelta(days=1), approved=True, test_only=True, evidence='Synthetic UI fixture only')
        users = get_user_model().objects
        self.member = users.create_user('play-draft-member@example.test', PASSWORD, is_verified=True)
        self.staff = users.create_user('play-draft-staff@example.test', PASSWORD, is_verified=True, is_staff=True, is_superuser=True)
        self.path = f'/en/play/{self.edition.pk}/'

    def test_film_is_not_ready_on_a_draft_for_readers(self):
        sign_in(self.client, self.member)
        for query in ({}, {'mode': 'film'}):
            response = self.client.get(self.path, query)
            self.assertEqual(response.status_code, 404)
            self.assertNotIn('bootstrap', response.context)
        self.client.logout()
        sign_in(self.client, self.staff)
        from accounts.models import Preferences
        prefs = Preferences.objects.get_or_create(user=self.staff)[0]; prefs.low_data_mode = True; prefs.save()
        response = self.client.get(self.path, {'mode': 'film'})
        self.assertEqual(response.status_code, 200)
        boot = response.context['bootstrap']
        self.assertTrue(boot['film']['enabled'])
        self.assertEqual(boot['film']['chapters'][0]['asset_id'], str(self.film.id))
        self.assertIs(boot['modes']['film']['ready'], True)
        self.assertIs(boot['modes']['audio']['ready'], False)
        self.assertEqual(boot['initial_mode'], 'film')  # staff draft review is exempt from the low-data rule
        response = self.client.get(self.path)
        self.assertEqual(response.status_code, 404)
        self.assertNotIn('bootstrap', response.context)

    def test_staff_title_page_opens_the_draft_film_with_explicit_mode(self):
        """Spec 3.2 "Staff reviewing a draft" (Task 7 M1): a reviewer of a draft with a film sees Play story · Film linking
        to /play/ with an explicit ?mode=film, never "Coming soon". The draft film is still never the default link."""
        sign_in(self.client, self.staff)
        response = self.client.get(f'/en/titles/{self.edition.pk}/')
        self.assertEqual(response.status_code, 200)
        html = response.content.decode()
        row = format_row(html)
        self.assertNotIn('Coming soon', row)
        self.assertNotIn('format-row-soon', row)
        film_url = f'{self.path}?mode=film'
        self.assertIn(f'href="{film_url}"', row)
        self.assertRegex(row, r'Play story <span class="fine">Film</span>')
        self.assertEqual([href for href, _ in play_story_links(html)], [film_url])
        self.assertNotIn(f'href="{self.path}"', html)
        # The link it gives really opens the draft film for the reviewer.
        boot = self.client.get(self.path, {'mode': 'film'}).context['bootstrap']
        self.assertEqual((boot['initial_mode'], boot['film']['draft_review']), ('film', True))


class NeitherModeTests(TestCase):
    def test_neither_mode_is_404(self):
        from django.contrib.auth import get_user_model
        from reader.test_journey import make_book
        edition, _ = make_book(units=1)
        user = get_user_model().objects.create_user('play-neither@example.test', PASSWORD, is_verified=True)
        sign_in(self.client, user)
        with override_settings(FEATURES={**settings.FEATURES, 'audio': True, 'video': True}):
            response = self.client.get(f'/en/play/{edition.pk}/')
        self.assertEqual(response.status_code, 404)
        self.assertEqual(response.context['error_key'], 'not_available')


class LegacyRedirectTests(TestCase):
    def setUp(self):
        self.edition = uuid.uuid4(); self.unit = uuid.uuid4()

    def location(self, path):
        response = self.client.get(path)
        self.assertEqual(response.status_code, 302)
        return response['Location']

    def test_legacy_listen_redirects_with_query(self):
        self.assertEqual(self.location(f'/en/listen/{self.edition}/?unit_id={self.unit}&position_ms=5000&return_to=%2Fen%2Fvault%2F'),
                         f'/en/play/{self.edition}/?unit_id={self.unit}&position_ms=5000&return_to=%2Fen%2Fvault%2F&mode=audio')

    def test_legacy_listen_unit_redirects(self):
        self.assertEqual(self.location(f'/en/listen/{self.edition}/{self.unit}/'), f'/en/play/{self.edition}/{self.unit}/?mode=audio')

    def test_legacy_watch_redirects_to_film_mode(self):
        self.assertEqual(self.location(f'/en/watch/{self.edition}/?position_ms=1'), f'/en/play/{self.edition}/?position_ms=1&mode=film')

    def test_legacy_redirect_keeps_existing_mode(self):
        query = urlsplit(self.location(f'/en/watch/{self.edition}/?mode=audio')).query
        self.assertEqual([value for key, value in parse_qsl(query) if key == 'mode'], ['audio'])

    def test_legacy_routes_keep_their_names(self):
        from django.urls import reverse
        self.assertEqual(reverse('web:player', args=['en', self.edition]), f'/en/listen/{self.edition}/')
        self.assertEqual(reverse('web:video', args=['en', self.edition]), f'/en/watch/{self.edition}/')
        self.assertEqual(reverse('web:play-preview', args=['en', self.edition]), f'/en/play/{self.edition}/preview/')

    def test_redirects_reveal_nothing(self):
        from django.contrib.auth import get_user_model
        from reader.test_journey import make_book
        known, _ = make_book(units=1)
        user = get_user_model().objects.create_user('play-redirect@example.test', PASSWORD, is_verified=True)
        sign_in(self.client, user)
        with override_settings(FEATURES={**settings.FEATURES, 'audio': True, 'video': True}):
            for edition in (uuid.uuid4(), known.pk):
                with self.subTest(edition=edition):
                    location = self.location(f'/en/listen/{edition}/?unit_id=x')
                    self.assertEqual(location, f'/en/play/{edition}/?unit_id=x&mode=audio')
                    self.assertEqual(self.client.get(location).status_code, 404)


class PreviewPlayTests(TestCase):
    def setUp(self):
        from library import test_audio_preview as preview_fixtures
        preview_fixtures.PublicAudioPreviewTests.setUp(self)

    def test_legacy_preview_redirects(self):
        edition = self.revision.edition_id
        response = self.client.get(f'/en/listen/{edition}/preview/?utm_source=x')
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response['Location'], f'/en/play/{edition}/preview/?utm_source=x')
        target = self.client.get(response['Location'])
        self.assertEqual(target.status_code, 200)
        self.assertIn('id="player-bootstrap"', target.content.decode())
        self.assertEqual(target.context['bootstrap']['preview']['unit_id'], str(self.unit.id))

    def test_preview_full_player_url_is_play_audio(self):
        edition = self.revision.edition_id
        boot = self.client.get(f'/en/play/{edition}/preview/').context['bootstrap']
        self.assertEqual(boot['full_player_url'], f'/en/play/{edition}/?unit_id={self.unit.id}&mode=audio')
        self.assertEqual(parse_qs(urlsplit(boot['sign_in_url']).query)['return_to'], [boot['full_player_url']])

    def test_play_pages_are_noindex(self):
        html = self.client.get(f'/en/play/{self.revision.edition_id}/preview/').content.decode()
        self.assertRegex(html, r'<meta name="robots" content="noindex')


# Task 7: entry points (title page, reader switch, preview ending), the story island script and the switch style.

def actions_row(html):
    return html.split('<div class="actions">', 1)[1].split('</div>', 1)[0]


def format_row(html):
    return html.split('class="format-row"', 1)[1].split('</ul>', 1)[0]


def play_story_links(html):
    """The title page's ▶ Play story actions: (href, inner HTML)."""
    return re.findall(r'<a class="button secondary" href="([^"]*)"(?: data-funnel-[a-z]+="[^"]*")*>((?:(?!</a>).)*Play story(?:(?!</a>).)*)</a>', actions_row(html))


class TitlePlayStoryMixin:
    def title_html(self):
        response = self.client.get(f'/en/titles/{self.edition.pk}/')
        self.assertEqual(response.status_code, 200)
        return response.content.decode()

    def play_href(self):
        links = play_story_links(self.title_html())
        self.assertEqual(len(links), 1, links)
        return links[0][0].replace('&amp;', '&')


class TitleAudioOnlyTests(TitlePlayStoryMixin, PlayFixture, TestCase):
    def test_title_has_exactly_one_play_story_action(self):
        import html as htmllib
        html = self.title_html()
        actions = actions_row(html)
        links = play_story_links(html)
        self.assertEqual(len(links), 1, actions)
        self.assertEqual(links[0][1], '<span aria-hidden="true">▶</span> Play story')
        self.assertEqual(re.sub(r'<span aria-hidden="true">.*?</span>', '', links[0][1]).strip(), 'Play story')
        self.assertRegex(actions, r'<a class="button" href="/en/read/[^"]+">')
        # The page's own content: the shared header nav carries Read/Listen/Watch links, so the old-action check reads <main> only.
        main = html.split('<main', 1)[1].split('</main>', 1)[0]
        text = htmllib.unescape(re.sub(r'<script\b.*?</script>', '', main, flags=re.S))  # the UI string catalogue still ships old keys
        for gone in ('Listen to this edition', 'Listen to the free sample', '>Watch<'):
            self.assertNotIn(gone, text)
        self.assertNotIn(f'/en/listen/{self.edition.pk}/', html)
        self.assertNotIn(f'/en/watch/{self.edition.pk}/', html)

    def test_signed_in_play_story_links_to_play(self):
        self.assertEqual(self.play_href(), f'/en/play/{self.edition.pk}/')

    def test_signed_out_play_story_without_sample_goes_to_sign_in(self):
        self.client.logout()
        target = urlsplit(self.play_href())
        self.assertEqual(target.path, '/en/sign-in/')
        self.assertEqual(parse_qs(target.query)['return_to'], [f'/en/play/{self.edition.pk}/'])

    def test_title_format_row_suffix(self):
        import html as htmllib
        row = format_row(self.title_html())
        self.assertIn('class="format-sep" aria-hidden="true"', row)
        items = re.findall(r'<li>(.*?)</li>', row, re.S)
        self.assertEqual(len(items), 2, row)
        play = items[1].replace('<span class="format-sep" aria-hidden="true">·</span>', '')
        self.assertIn(f'href="/en/play/{self.edition.pk}/"', play)
        self.assertEqual(re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', htmllib.unescape(play))).strip(), 'Play story Audio')
        self.assertNotIn('Listen', play)
        self.assertNotIn('Coming soon', row)
        # Offered (audio is in the edition's formats) but switched off: Play story · Coming soon, without a link.
        with override_settings(FEATURES={**settings.FEATURES, 'audio': False, 'video': False}):
            row = format_row(self.title_html())
        soon = re.findall(r'<span class="format-row-item format-row-soon">.*?</span></span>', row)
        self.assertEqual(len(soon), 1, row)
        self.assertIn('Play story', soon[0])
        self.assertIn('Coming soon', soon[0])
        self.assertNotIn('href', soon[0])

    def test_title_hides_play_story_when_no_media_is_offered(self):
        from library import services
        real = services.edition_detail
        def reader_only(*args, **kwargs):
            data = real(*args, **kwargs)
            return {**data, 'formats': [f for f in data['formats'] if f == 'reader']}
        with mock.patch('library.services.edition_detail', reader_only):
            html = self.title_html()
        self.assertNotIn('Play story', format_row(html))
        self.assertEqual(play_story_links(html), [])

    def test_no_play_story_action_when_switched_off(self):
        with override_settings(FEATURES={**settings.FEATURES, 'audio': False, 'video': False}):
            html = self.title_html()
        self.assertEqual(play_story_links(html), [])


class TitleFilmAndAudioTests(TitlePlayStoryMixin, PlayFixture, TestCase):
    with_film = True

    def test_title_format_row_suffix(self):
        row = format_row(self.title_html())
        self.assertIn('Film and audio', row)
        self.assertEqual(row.count('Play story'), 1)
        self.assertNotIn('Coming soon', row)
        with override_settings(FEATURES={**settings.FEATURES, 'audio': False, 'video': True}):
            row = format_row(self.title_html())
        self.assertRegex(row, r'Play story <span class="fine">Film</span>')

    def test_title_has_exactly_one_play_story_action(self):
        self.assertEqual(self.play_href(), f'/en/play/{self.edition.pk}/')
        self.assertEqual(len(re.findall(r'class="fine ai-disclosure"', self.title_html())), 1)
        self.assertIn('audio and film are AI-generated', self.title_html().replace('&#x27;', "'"))


@override_settings(FREE_ACCESS_ENABLED=False)
class ContentsFallbackTests(TitlePlayStoryMixin, PlayFixture, TestCase):
    """Read locked: each part opens Play story at that part."""
    with_film = True
    policy = {'reader': 'paid', 'audio': 'free', 'video': 'free'}

    def setUp(self):
        super().setUp()
        self.user.is_staff = False; self.user.is_superuser = False; self.user.save()

    def locked(self):
        from library import services
        real = services.edition_detail
        def no_preview(*args, **kwargs):
            return {**real(*args, **kwargs), 'preview_available': False}
        return mock.patch('library.services.edition_detail', no_preview)

    def contents(self, html):
        return html.split('class="unit-list"', 1)[1].split('</ol>', 1)[0]

    def test_contents_fallback_uses_play(self):
        with self.locked():
            contents = self.contents(self.title_html())
        hrefs = [href.replace('&amp;', '&') for href in re.findall(r'<a href="([^"]+)"', contents)]
        self.assertEqual(hrefs, [f'/en/play/{self.edition.pk}/?unit_id={unit}' for unit in (self.unit.id, self.second.id)])
        self.assertNotIn('/listen/', contents)
        self.assertNotIn('/watch/', contents)

    def test_signed_out_contents_fallback_uses_the_play_target(self):
        self.client.logout()
        with self.locked():
            contents = self.contents(self.title_html())
        hrefs = [href.replace('&amp;', '&') for href in re.findall(r'<a href="([^"]+)"', contents)]
        self.assertEqual(len(hrefs), 2, contents)
        for href, unit in zip(hrefs, (self.unit.id, self.second.id)):
            target = urlsplit(href)
            self.assertEqual(target.path, '/en/sign-in/')
            self.assertEqual(parse_qs(target.query)['return_to'], [f'/en/play/{self.edition.pk}/?unit_id={unit}'])


class TitleSampleTests(TitlePlayStoryMixin, TestCase):
    def setUp(self):
        from library import test_audio_preview as preview_fixtures
        preview_fixtures.PublicAudioPreviewTests.setUp(self)
        self.edition = self.revision.edition

    def test_signed_out_play_story_opens_the_sample(self):
        self.assertEqual(self.play_href(), f'/en/play/{self.edition.pk}/preview/')
        self.assertNotIn('Listen to the free sample', re.sub(r'<script\b.*?</script>', '', self.title_html(), flags=re.S))

    def test_signed_in_play_story_skips_the_sample(self):
        sign_in(self.client, self.user)
        self.assertEqual(self.play_href(), f'/en/play/{self.edition.pk}/')


class ReaderPlaySwitchTests(PlayFixture, TestCase):
    with_film = True

    def reader_html(self, **headers):
        response = self.client.get(f'/en/read/{self.edition.pk}/{self.unit.id}/', **headers)
        self.assertEqual(response.status_code, 200)
        return response

    def switch(self, html):
        return html.split('id="reader-format-slot">', 1)[1].split('</nav>', 1)[0]

    def test_reader_switch_has_one_play_item_without_mode(self):
        response = self.reader_html()
        switch = self.switch(response.content.decode())
        items = re.findall(r'<a [^>]*data-format-switch="([^"]+)"[^>]*>(.*?)</a>', switch)
        self.assertEqual(items, [('play', 'Play story')])
        link = re.search(r'<a [^>]*data-format-switch="play"[^>]*>', switch).group(0)
        href = re.search(r'href="([^"]+)"', link).group(1).replace('&amp;', '&')
        self.assertEqual(href, f'/en/play/{self.edition.pk}/?unit_id={self.unit.id}')
        self.assertNotIn('mode=', href)
        self.assertIn('data-audio-ready="true"', link)
        self.assertIn('data-film-ready="true"', link)
        self.assertIn('data-initial-mode="film"', link)
        self.assertEqual(response.context['bootstrap']['player_url'], f'/en/play/{self.edition.pk}/')
        prefs = self.prefs(); prefs.low_data_mode = True; prefs.save()
        link = re.search(r'<a [^>]*data-format-switch="play"[^>]*>', self.switch(self.reader_html().content.decode())).group(0)
        self.assertIn('data-initial-mode="audio"', link)
        self.assertNotIn('mode=', re.search(r'href="([^"]+)"', link).group(1))

    def test_reader_switch_follows_remembered_choice_and_readiness(self):
        prefs = self.prefs(); prefs.play_mode = 'audio'; prefs.save()
        link = re.search(r'<a [^>]*data-format-switch="play"[^>]*>', self.switch(self.reader_html().content.decode())).group(0)
        self.assertIn('data-initial-mode="audio"', link)
        with override_settings(FEATURES={**settings.FEATURES, 'audio': True, 'video': False}):
            prefs.play_mode = 'film'; prefs.save()
            link = re.search(r'<a [^>]*data-format-switch="play"[^>]*>', self.switch(self.reader_html().content.decode())).group(0)
        self.assertIn('data-film-ready="false"', link)
        self.assertIn('data-initial-mode="audio"', link)
        with override_settings(FEATURES={**settings.FEATURES, 'audio': False, 'video': False}):
            self.assertNotIn('data-format-switch', self.reader_html().content.decode())


@override_settings(FREE_ACCESS_ENABLED=True, MAISON_LOCAL_FIXTURES=True)
class PreviewEndingPlayTests(TestCase):
    edition = '20000000-0000-4000-8000-000000000001'
    unit = '40000000-0000-4000-8000-000000000001'

    @classmethod
    def setUpClass(cls):
        import tempfile
        cls.media = tempfile.TemporaryDirectory(prefix='maison-play-preview-end-')
        cls.media_override = override_settings(MEDIA_ROOT=cls.media.name); cls.media_override.enable()
        super().setUpClass()

    @classmethod
    def tearDownClass(cls):
        super().tearDownClass(); cls.media_override.disable(); cls.media.cleanup()

    @classmethod
    def setUpTestData(cls):
        import io
        from django.core.management import call_command
        call_command('seed_local_pilot', stdout=io.StringIO())

    def page(self, formats, sample=None, features=None):
        from library import services
        real = services.edition_detail
        def detail(*args, **kwargs):
            return {**real(*args, **kwargs), 'formats': list(formats)}
        with mock.patch('library.services.edition_detail', detail), \
                mock.patch('web.views.public_preview_data', return_value={'audio': sample} if sample else {}), \
                override_settings(FEATURES={**settings.FEATURES, **(features or {'audio': True, 'video': True})}):
            return self.client.get(f'/en/read/{self.edition}/{self.unit}/')

    def boot(self, response):
        return response.context['bootstrap']

    def fallback(self, response):
        return response.content.decode().split('data-preview-fallback', 1)[1].split('</section>', 1)[0]

    def test_preview_ending_offers_play(self):
        response = self.page(['reader', 'audio'])
        boot = self.boot(response)
        self.assertEqual(boot['formats'], {'play': True})
        target = urlsplit(boot['play_sign_in_url'])
        self.assertEqual(target.path, '/en/sign-in/')
        self.assertEqual(parse_qs(target.query)['return_to'], [f'/en/play/{self.edition}/'])
        self.assertNotIn('listen_sign_in_url', boot)
        self.assertNotIn('watch_sign_in_url', boot)
        fallback = self.fallback(response)
        self.assertIn('Sign in free to play the story', fallback)
        self.assertIn(f'href="{boot["play_sign_in_url"]}"'.replace('&', '&amp;'), fallback)
        self.assertNotIn('Sign in free to listen', fallback)
        self.assertNotIn('Sign in free to watch', fallback)
        sampled = self.boot(self.page(['reader', 'audio'], sample={'unit_id': self.unit, 'asset_id': str(uuid.uuid4())}))
        self.assertEqual(sampled['play_sign_in_url'], f'/en/play/{self.edition}/preview/')
        self.assertEqual(self.boot(self.page(['reader', 'video']))['formats'], {'play': True})

    def test_preview_ending_without_media_offers_no_play(self):
        response = self.page(['reader'])
        self.assertEqual(self.boot(response)['formats'], {'play': False})
        self.assertNotIn('play_sign_in_url', self.boot(response))
        self.assertNotIn('play the story', self.fallback(response))
        flagged = self.page(['reader', 'audio', 'video'], features={'audio': False, 'video': False})
        self.assertEqual(self.boot(flagged)['formats'], {'play': False})


class BengaliTitlesTests(TitlePlayStoryMixin, PlayFixture, TestCase):
    title_bn = 'বিচারক'
    part_bn = 'প্রথম পর্ব'

    def before_publish(self):
        self.revision.edition.locale = 'bn'; self.revision.edition.save()
        self.revision.title = self.title_bn
        self.unit.title = self.part_bn; self.unit.save()
        Unit.objects.create(revision=self.revision, title='দ্বিতীয় পর্ব', ordinal=2)

    def test_bengali_titles_untouched(self):
        html = self.title_html()
        self.assertIn(f'<h1 lang="bn">{self.title_bn}</h1>', html)
        self.assertIn(f'lang="bn">{self.part_bn}</a>', html)
        play = self.get().content.decode()
        self.assertIn(f'<h1 lang="bn">{self.title_bn}</h1>', play)
        boot = self.boot()
        self.assertEqual(boot['title'], self.title_bn)
        self.assertEqual(boot['locale'], 'bn')
        self.assertEqual(boot['audio']['chapters'][0]['title'], self.part_bn)


def css_specificity(selector):
    """(ids, classes/attributes/pseudo-classes, elements) of one simple CSS selector; :not() counts its argument."""
    selector = re.sub(r'::?[a-z-]+(?=[\s{,]|$)', lambda m: '' if m.group(0).startswith('::') else '.pc', selector)
    selector = re.sub(r':not\(([^)]*)\)', r' \1', selector)
    ids = len(re.findall(r'#[\w-]+', selector))
    classes = len(re.findall(r'\.[\w-]+|\[[^\]]+\]', selector))
    elements = len(re.findall(r'(?:^|[\s>+~])([a-zA-Z][\w-]*)', selector))
    return ids, classes, elements


class PlayModeStyleTests(TestCase):
    def css(self):
        from pathlib import Path
        return (Path(settings.BASE_DIR) / 'static/maison/room/room.css').read_text()

    def rule(self, css, selector):
        """(position, specificity) of the rule whose selector list contains this exact selector."""
        for match in re.finditer(r'(?:^|})\s*([^{}]+)\{', css):
            if selector in [part.strip() for part in match.group(1).split(',')]:
                return match.start(1), css_specificity(selector)
        self.fail(f'no rule for {selector}')

    def test_play_mode_switch_styles(self):
        css = self.css()
        self.assertRegex(css, r'\.room-focused \.room-page \.play-mode button\[aria-pressed=true\]\{[^}]*var\(--gold\)')
        self.assertRegex(css, r'\.room-focused \.play-mode :focus-visible\{[^}]*outline-color:var\(--gold-on-dark\)')
        self.assertRegex(css, r'\.room-focused \.room-page \.play-mode button\[aria-disabled=true\]\{[^}]*opacity:\.45')
        self.assertRegex(css, r'\.room-focused \.room-page \.play-mode button\{[^}]*min-height:48px[^}]*border-radius:999px[^}]*background:transparent')
        for colour in re.findall(r'\.play-mode[^{]*\{([^}]*)\}', css):
            self.assertNotRegex(colour, r'#[0-9A-Fa-f]{3,8}\b', 'no new colour values: tokens only')

    def test_play_mode_rules_win_over_room_button_rules(self):
        """The switch sits in <main class="room-page">; the room's generic button rules must not reshape it
        (4px corner, --surface fill, gold-deep hover). A later rule of equal or higher specificity wins."""
        css = self.css()
        self.assertEqual(css_specificity('.room-page button:not(.turn-btn):not(.turn-dot)'), (0, 3, 1))
        for room, ours in (('.room-page button:not(.turn-btn):not(.turn-dot)', '.room-focused .room-page .play-mode button'),
                           ('.room-page button:not(.turn-btn):not(.turn-dot):hover', '.room-focused .room-page .play-mode button:hover'),
                           ('.room-page button:not(.turn-btn):not(.turn-dot):hover', '.room-focused .room-page .play-mode button[aria-disabled=true]:hover')):
            with self.subTest(ours=ours):
                room_at, room_rank = self.rule(css, room)
                our_at, our_rank = self.rule(css, ours)
                self.assertGreaterEqual(our_rank, room_rank)
                self.assertGreater(our_at, room_at)

    def test_play_mode_rules_also_match_outside_main(self):
        """Audio mode moves #story-island into #persistent-media, outside <main class="room-page">: every switch state
        needs a selector without .room-page, in the same rule as its .room-page form."""
        css = self.css()
        for state in ('button', 'button:hover', 'button[aria-pressed=true]', 'button[aria-disabled=true]', 'button[aria-disabled=true]:hover'):
            with self.subTest(state=state):
                plain_at, _ = self.rule(css, f'.room-focused .play-mode {state}')
                main_at, _ = self.rule(css, f'.room-focused .room-page .play-mode {state}')
                self.assertEqual(plain_at, main_at)
        self.rule(css, '.room-focused .play-mode :focus-visible')
        # Outside main the only competing button rules are app.css's unscoped ones (0,0,1)-(0,1,1); ours are (0,2,1)+.
        self.assertGreater(css_specificity('.room-focused .play-mode button'), css_specificity('button:hover'))


class LowDataSettingsTests(PlayFixture, TestCase):
    with_film = True

    def before_publish(self):
        raw = b'rendition 48'
        self.low = Asset.objects.create(revision=self.revision, unit=self.unit, kind='audio_chapter', state='ready', storage_key=f'revisions/{self.revision.id}/{uuid.uuid4()}',
                                        sha256=hashlib.sha256(raw).hexdigest(), bytes=len(raw), content_type='audio/mpeg')
        storage.put_private(self.low.storage_key, raw, 'audio/mpeg')
        self.revision.validation_evidence['media_assets'][str(self.low.id)] = {'sha256': self.low.sha256, 'unit_id': str(self.unit.id), 'duration_ms': self.unit.duration_ms,
                                                                               'quality_kbps': 48, 'prepared': True, 'measurement_evidence': 'synthetic isolated test only'}

    def test_settings_ships_the_low_data_label(self):
        import json
        response = self.client.get('/en/settings/')
        self.assertEqual(response.status_code, 200)
        raw = re.search(r'<script id="ui-catalogue" type="application/json">(.*?)</script>', response.content.decode(), re.S).group(1)
        self.assertEqual(json.loads(raw)['low_data_mode'], 'Low data: start stories in Audio only')

    def test_low_data_patch_starts_play_in_audio(self):
        import json
        before = self.boot()
        self.assertEqual(before['initial_mode'], 'film')
        self.assertEqual(before['audio']['chapters'][0]['quality_kbps'], 96)
        version = self.client.get('/api/v1/me/preferences').json()['version']
        response = self.client.generic('PATCH', '/api/v1/me/preferences', json.dumps({'low_data_mode': True}), content_type='application/json',
                                       HTTP_IDEMPOTENCY_KEY=str(uuid.uuid4()), HTTP_IF_MATCH=f'"v{version}"')
        self.assertEqual(response.status_code, 200, response.content)
        boot = self.boot()
        self.assertEqual(boot['initial_mode'], 'audio')
        self.assertEqual(boot['audio']['chapters'][0]['quality_kbps'], 48)
        self.assertEqual(boot['audio']['chapters'][0]['asset_id'], str(self.low.id))


CREDIT = {'license': 'CC-BY-SA-4.0', 'license_url': 'https://creativecommons.org/licenses/by-sa/4.0/',
          'attribution': 'Fixture story by Fixture Author; Bengali Wikisource transcription and its contributors.',
          'contributors_url': 'https://bn.wikisource.org/w/index.php?title=Fixture&action=history'}


class _CreditBase(TitlePlayStoryMixin, PlayFixture):
    """The text-source credit (CC BY-SA: creator credit, licence link, note of changes) on the title and Play story pages."""
    credit = CREDIT

    def before_publish(self):
        if self.credit is not None:
            self.revision.validation_evidence = {**self.revision.validation_evidence, 'text_source': dict(self.credit)}

    def pages(self):
        return [self.title_html(), self.client.get(self.path).content.decode()]

    @staticmethod
    def credit_lines(html):
        return re.findall(r'<p class="fine text-source">(.*?)</p>', html, re.S)


class TextSourceShownTests(_CreditBase, TestCase):
    def test_title_and_play_pages_show_the_credit_with_the_licence_link_and_a_note_of_changes(self):
        import html as htmllib
        for page in self.pages():
            lines = self.credit_lines(page)
            self.assertEqual(len(lines), 1)
            text = htmllib.unescape(lines[0])
            for part in ('Text source:', 'Fixture story by Fixture Author', 'CC BY-SA 4.0', 'Contributors',
                         'Adapted for reading and listening.'):
                self.assertIn(part, text)
            self.assertIn('href="https://creativecommons.org/licenses/by-sa/4.0/" rel="license noopener"', lines[0])
            self.assertIn('href="https://bn.wikisource.org/w/index.php?title=Fixture&amp;action=history" rel="noopener"', lines[0])


class NoTextSourceTests(_CreditBase, TestCase):
    credit = None

    def test_a_revision_without_a_credit_shows_no_credit_line(self):
        for page in self.pages():
            self.assertEqual(self.credit_lines(page), [])


class UnsafeTextSourceTests(_CreditBase, TestCase):
    credit = {**CREDIT, 'license_url': 'javascript:alert(1)'}

    def test_a_credit_whose_licence_link_is_not_https_shows_nothing(self):
        for page in self.pages():
            self.assertEqual(self.credit_lines(page), [])


class InsecureContributorsLinkTests(_CreditBase, TestCase):
    credit = {**CREDIT, 'contributors_url': 'http://insecure.example/'}

    def test_a_non_https_contributors_link_is_dropped_but_the_credit_stays(self):
        for page in self.pages():
            lines = self.credit_lines(page)
            self.assertEqual(len(lines), 1)
            self.assertNotIn('insecure.example', lines[0])
            self.assertIn('rel="license noopener"', lines[0])


class CreditOutsideIslandTests(_CreditBase, TestCase):
    def test_play_credit_sits_outside_the_hydrated_story_island(self):
        html = self.client.get(self.path).content.decode()
        island = html[html.index('<div id="story-island">'):]
        island = island[:island.index('</div>')]
        self.assertNotIn('text-source', island)
        self.assertEqual(len(self.credit_lines(html)), 1)
