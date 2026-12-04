"""Video page boot for private R2 films: provider, hash, captions, and no Stream host."""
import uuid
from datetime import timedelta
from django.conf import settings
from django.test import TestCase, override_settings
from django.utils import timezone
from library import test_media_providers as fixtures
from library.models import Asset, Unit, Rights


@override_settings(VIDEO_PROVIDER='r2')
class VideoFilmBootTests(TestCase):
    def setUp(self):
        fixtures.MeasuredAudioTests.setUp(self)
        self.revision.access_policy['video'] = 'free'
        self.revision.save()
        self.unit.duration_ms = 6000
        self.unit.save()
        self.second = Unit.objects.create(revision=self.revision, title='Original fixture chapter 2', ordinal=2, duration_ms=6000)
        # The film's own length differs from the unit's: it carries its own end card.
        self.film = Asset.objects.create(revision=self.revision, unit=self.unit, kind='video', provider='r2', state='ready', storage_key=f'revisions/{self.revision.id}/{uuid.uuid4().hex}', sha256='b'*64, bytes=100, content_type='video/mp4', duration_ms=9000)
        self.film2 = Asset.objects.create(revision=self.revision, unit=self.second, kind='video', provider='r2', state='ready', storage_key=f'revisions/{self.revision.id}/{uuid.uuid4().hex}', sha256='c'*64, bytes=100, content_type='video/mp4', duration_ms=6000)
        self.captions = Asset.objects.create(revision=self.revision, unit=self.unit, kind='video_captions', provider='r2', state='ready', storage_key=f'revisions/{self.revision.id}/{uuid.uuid4().hex}', sha256='d'*64, bytes=10, content_type='text/vtt')
        self.third = Unit.objects.create(revision=self.revision, title='Original fixture chapter 3', ordinal=3, duration_ms=6000)
        self.film3 = Asset.objects.create(revision=self.revision, unit=self.third, kind='video', provider='r2', state='ready', storage_key=f'revisions/{self.revision.id}/{uuid.uuid4().hex}', sha256='e'*64, bytes=100, content_type='video/mp4', duration_ms=6000)
        Asset.objects.create(revision=self.revision, unit=self.third, kind='video_captions', provider='r2', state='processing', storage_key=f'revisions/{self.revision.id}/{uuid.uuid4().hex}', sha256='f'*64, bytes=10, content_type='text/vtt')
        Rights.objects.create(revision=self.revision, format='video', action='read', territories=['IN'], starts_at=timezone.now()-timedelta(days=1), ends_at=timezone.now()+timedelta(days=1), approved=True, test_only=True, evidence='Synthetic UI fixture only')
        self.before_live()
        self.revision.state = 'live'; self.revision.published_at = timezone.now(); self.revision.save()
        self.revision.edition.live_revision = self.revision; self.revision.edition.save()
        self.path = f'/en/watch/{self.revision.edition_id}/'
        override = override_settings(FEATURES={**settings.FEATURES, 'video': True})
        override.enable(); self.addCleanup(override.disable)
        self.client.post('/en/sign-in/', {'email': self.user.email, 'password': 'Test-Only-Password-47', 'password_purpose_consent': 'on', 'password_purpose_version': 'password-account-v1'})

    def before_live(self):
        """Fixture rows a subclass adds while the revision is still a draft (a live revision's content is frozen)."""

    def boot(self, **query):
        legacy = self.client.get(self.path, query)
        self.assertEqual(legacy.status_code, 302)
        self.assertTrue(legacy['Location'].startswith(f'/en/play/{self.revision.edition_id}/?'))
        self.assertIn('mode=film', legacy['Location'])
        return self.client.get(legacy['Location']).context['bootstrap']['film']

    def test_r2_film_listed_when_duration_differs_from_unit(self):
        boot = self.boot()
        self.assertTrue(boot['enabled'])
        self.assertIn(str(self.film.id), [c['asset_id'] for c in boot['chapters']])
        self.assertEqual(boot['chapters'][0]['duration_ms'], 9000)

    def test_boot_chapter_has_provider_sha_and_captions_url(self):
        chapters = {c['asset_id']: c for c in self.boot()['chapters']}
        first = chapters[str(self.film.id)]
        self.assertEqual(first['provider'], 'r2')
        self.assertEqual(first['sha256'], 'b'*64)
        self.assertEqual(first['captions_url'], f'/api/v1/content/video-captions/{self.film.id}')
        self.assertEqual(set(first), {'asset_id', 'unit_id', 'duration_ms', 'title', 'provider', 'sha256', 'captions_url', 'episodes', 'acts'})
        self.assertIsNone(chapters[str(self.film2.id)]['captions_url'])

    def test_unready_captions_give_no_url(self):
        chapters = {c['asset_id']: c for c in self.boot()['chapters']}
        self.assertIsNone(chapters[str(self.film3.id)]['captions_url'])

    @override_settings(STREAM_CUSTOMER_HOST='customer-fixture.cloudflarestream.com')
    def test_no_stream_host_in_boot_for_r2(self):
        from unittest import mock
        with mock.patch('library.stream.customer_host', side_effect=AssertionError('Stream host read for r2')):
            boot = self.boot()
        self.assertTrue(boot['enabled'])
        self.assertNotIn('stream_customer_host', boot)

    @override_settings(VIDEO_PROVIDER='stream', STREAM_CUSTOMER_HOST='customer-fixture.cloudflarestream.com')
    def test_r2_only_rows_are_inert_when_stream_is_chosen(self):
        self.assertIsNone(self.boot())  # only r2 rows exist: no film for this provider


@override_settings(VIDEO_PROVIDER='r2')
class VideoStartPositionTests(VideoFilmBootTests):
    """The reader's Watch switch opens the film with ?unit_id=&position_ms=; the page seeds the player from it."""

    def test_position_ms_seeds_the_start_of_the_selected_film(self):
        boot = self.boot(unit_id=str(self.unit.id), position_ms='4200')
        self.assertEqual(boot['start_asset_id'], str(self.film.id))
        self.assertEqual(boot['start_ms'], 4200)

    def test_position_is_clamped_to_the_films_own_duration(self):
        self.assertEqual(self.boot(unit_id=str(self.unit.id), position_ms='999999')['start_ms'], 9000)  # film is 9000, unit 6000
        self.assertEqual(self.boot(unit_id=str(self.second.id), position_ms='999999')['start_ms'], 6000)

    def test_invalid_positions_are_ignored(self):
        for bad in ('', '-5', 'abc', '1.5', '1e3', ' 7', '٣', '9' * 40):
            boot = self.boot(unit_id=str(self.unit.id), position_ms=bad)
            self.assertNotIn('start_ms', boot, bad)
            self.assertEqual(boot['start_asset_id'], str(self.film.id))

    def test_position_without_a_selected_film_is_ignored(self):
        self.assertNotIn('start_ms', self.boot(position_ms='4200'))

    def test_boot_gives_the_reader_unit_url_template_for_watch_to_read(self):
        boot = self.boot()
        self.assertEqual(boot['reader_unit_url'], f'/en/read/{self.revision.edition_id}/{{unit_id}}/')


@override_settings(VIDEO_PROVIDER='r2')
class EpisodeBootTests(TestCase):
    """Episodic films Task 14: the cue list stored by add-film reaches each film part's boot, or null; the checkout flag."""
    # Per test: the evidence entry's overrides (None stores no cue list).
    ENTRIES = {'test_episodes_null_when_evidence_sha_mismatch': {'sha256': '0'*64},
               'test_episodes_null_when_duration_differs': {'duration_ms': 818361}}
    setUp = VideoFilmBootTests.setUp
    boot = VideoFilmBootTests.boot

    def before_live(self):
        """The golden cue list (contracts/film-episodes.example.json) stored as add-film stores it, on a film of its length."""
        import json
        self.golden = json.loads((settings.BASE_DIR / 'contracts' / 'film-episodes.example.json').read_text())
        self.film.duration_ms = self.golden['duration_ms']; self.film.save()
        evidence = self.revision.validation_evidence
        evidence['media_assets'][str(self.film.id)] = {'sha256': self.film.sha256, 'unit_id': str(self.unit.id), 'duration_ms': self.film.duration_ms,
                                                       'acts': self.golden['acts'], 'episodes': self.golden['episodes'], 'episodes_sha256': 'a'*64,
                                                       **self.ENTRIES.get(self._testMethodName, {})}
        self.revision.validation_evidence = evidence; self.revision.save()

    def test_episodes_in_boot_from_evidence(self):
        chapters = {c['asset_id']: c for c in self.boot()['chapters']}
        self.assertEqual(chapters[str(self.film.id)]['episodes'], self.golden['episodes'])
        self.assertEqual(chapters[str(self.film.id)]['acts'], [])
        # A film without a cue list behaves exactly as before: both keys null.
        self.assertIsNone(chapters[str(self.film2.id)]['episodes'])
        self.assertIsNone(chapters[str(self.film2.id)]['acts'])

    def test_episodes_null_when_evidence_sha_mismatch(self):
        first = {c['asset_id']: c for c in self.boot()['chapters']}[str(self.film.id)]
        self.assertIsNone(first['episodes'])
        self.assertIsNone(first['acts'])

    def test_episodes_null_when_duration_differs(self):
        self.assertIsNone({c['asset_id']: c for c in self.boot()['chapters']}[str(self.film.id)]['episodes'])

    @override_settings(FREE_ACCESS_ENABLED=True)
    def test_checkout_on_false_under_free_access(self):
        from unittest import mock
        # Free access wins even where the Pass page would sell.
        with mock.patch('web.views.pass_market', return_value={'market_state': 'open'}):
            response = self.client.get(f'/en/play/{self.revision.edition_id}/', {'mode': 'film'})
        self.assertIs(response.context['bootstrap']['checkout_on'], False)

    def test_checkout_on_follows_the_pass_page_market_state(self):
        from unittest import mock
        for state, expected in (('open', True), ('closed', False), ('declare', False), ('no_paid_plan', False), ('edge_mismatch', False)):
            with mock.patch('web.views.pass_market', return_value={'market_state': state}):
                response = self.client.get(f'/en/play/{self.revision.edition_id}/', {'mode': 'film'})
            self.assertIs(response.context['bootstrap']['checkout_on'], expected, state)
        self.assertIs(self.client.get(f'/en/play/{self.revision.edition_id}/', {'mode': 'film'}).context['bootstrap']['checkout_on'], False)


class EpisodeStringTests(TestCase):
    def test_episode_strings_english_in_both_slots(self):
        from web.i18n import STRINGS
        expected = {'episode': 'Episode', 'next_episode_in': 'Next episode in {s} s', 'cancel_autoplay': 'Cancel', 'previously': 'Previously',
                    'skip_recap': 'Skip recap', 'watched': 'Watched', 'read_the_story': 'Read the story',
                    'hear_full_narration': 'Hear the full narration', 'play_episode': 'Play'}
        for key, english in expected.items():
            self.assertEqual(STRINGS[key], (english, english), key)
