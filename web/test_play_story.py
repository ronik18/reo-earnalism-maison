"""Play story (Film | Audio only): one /play/ view, one readiness rule, redirects from /listen/ and /watch/.

Spec docs/superpowers/specs/2026-11-30-play-story-design.md sections 3 to 5 and the owner answers.
"""
import re
import uuid
from datetime import timedelta
from unittest import mock
from urllib.parse import parse_qs, parse_qsl, urlsplit

from django.conf import settings
from django.test import TestCase, override_settings
from django.utils import timezone

from library import test_media_providers as fixtures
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
        self.revision.save()
        self.revision.state = 'live'; self.revision.published_at = timezone.now(); self.revision.save()
        self.edition = self.revision.edition
        self.edition.live_revision = self.revision; self.edition.save()
        self.path = f'/en/play/{self.edition.pk}/'
        override = override_settings(VIDEO_PROVIDER='r2', FEATURES={**settings.FEATURES, 'audio': True, 'video': True})
        override.enable(); self.addCleanup(override.disable)
        sign_in(self.client, self.user)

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

    def test_play_shell_has_heading_eyebrow_and_bootstrap_without_island_script(self):
        html = self.get().content.decode()
        self.assertIn('<div id="story-island"><p class="eyebrow">Play story</p>', html)
        self.assertIn(f'<h1 lang="{self.edition.locale}">', html)
        self.assertIn('id="story-bootstrap"', html)
        self.assertNotIn('class="pass-panel"', html)
        self.assertEqual(html.count('id="story-bootstrap"'), 1)
        # No story island script yet (Task 7 adds it): only the shell bundle is loaded from the build.
        dist_scripts = re.findall(r'<script[^>]+src="([^"]*/maison/dist/[^"]+)"', html)
        self.assertTrue(dist_scripts)
        self.assertFalse([src for src in dist_scripts if '/story' in src], dist_scripts)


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
