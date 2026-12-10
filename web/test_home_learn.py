"""The home page context carries up to six published learning tracks with their edition covers."""
import io
import tempfile

from django.core.management import call_command
from django.test import TestCase, override_settings
from django.urls import reverse

from learning.models import Lesson, Track
from library.models import Edition

EN = '20000000-0000-4000-8000-000000000001'
BN = '20000000-0000-4000-8000-000000000002'


@override_settings(LOCAL=True, MAISON_LOCAL_FIXTURES=True, FREE_ACCESS_ENABLED=True)
class HomeLearnCardsTests(TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory(); self.addCleanup(directory.cleanup)
        media = override_settings(MEDIA_ROOT=directory.name); media.enable(); self.addCleanup(media.disable)
        call_command('seed_local_pilot', stdout=io.StringIO())
        # The pilot seeds two interview tracks; these tests control the whole set.
        Track.objects.update(published=False)

    def track(self, title, **extra):
        values = dict(locale='en', kind='learning', description='Fixture', access='free', published=True)
        values.update(extra)
        return Track.objects.create(title=title, **values)

    def cards(self):
        response = self.client.get('/en/')
        self.assertEqual(response.status_code, 200)
        return response.context['learn_cards']

    def test_a_published_free_track_carries_its_edition_cover(self):
        track = self.track('Reading with covers', edition=Edition.objects.get(pk=EN))
        Lesson.objects.create(track=track, title='One', ordinal=1)
        Lesson.objects.create(track=track, title='Two', ordinal=2)
        [card] = self.cards()
        self.assertEqual((card['track_id'], card['title'], card['locale'], card['lesson_count'], card['free']),
                         (str(track.pk), 'Reading with covers', 'en', 2, True))
        self.assertEqual(card['url'], reverse('web:track', args=['en', track.pk]))
        self.assertTrue(card['cover']['url'])
        self.assertTrue(card['cover']['alt'])

    def test_a_track_without_a_live_edition_card_has_no_cover(self):
        self.track('No edition')
        Edition.objects.filter(pk=BN).update(live_revision=None)
        self.track('Edition not live', locale='bn', edition=Edition.objects.get(pk=BN))
        cards = {card['title']: card for card in self.cards()}
        self.assertEqual(set(cards), {'No edition', 'Edition not live'})
        self.assertIsNone(cards['No edition']['cover'])
        self.assertIsNone(cards['Edition not live']['cover'])

    def test_an_unpublished_or_denied_track_is_left_out(self):
        self.track('Shown')
        self.track('Draft', published=False)
        self.track('Not offered', access='deny')
        self.assertEqual([card['title'] for card in self.cards()], ['Shown'])

    def test_no_published_tracks_gives_an_empty_list(self):
        self.assertEqual(self.cards(), [])

    def test_at_most_six_cards_in_title_order(self):
        for number in range(8):
            self.track(f'Series {number}')
        self.assertEqual([card['title'] for card in self.cards()], [f'Series {number}' for number in range(6)])

    def test_a_territory_outside_the_free_rollout_gets_no_cards(self):
        self.track('Shown')
        with override_settings(MAISON_PUBLICATION_TERRITORIES=['US']):
            self.assertEqual(self.cards(), [])

    def test_the_card_count_is_bounded_not_per_track(self):
        for number in range(6):
            self.track(f'Series {number}', edition=Edition.objects.get(pk=EN))
        self.client.get('/en/')  # warm caches that are not part of the measurement
        with self.assertNumQueries(self.baseline_queries()):
            self.client.get('/en/')

    def baseline_queries(self):
        """Query count of the same page with a single track; six tracks must cost the same."""
        from django.db import connection
        from django.test.utils import CaptureQueriesContext
        Track.objects.exclude(title='Series 0').update(published=False)
        with CaptureQueriesContext(connection) as captured:
            self.client.get('/en/')
        Track.objects.update(published=True)
        return len(captured)

    def test_a_signed_in_member_gets_the_same_cards(self):
        from django.contrib.auth import get_user_model
        self.track('Shown')
        user = get_user_model().objects.create_user('member@example.test', 'Learn-Home-Passphrase-2026', is_verified=True)
        self.client.force_login(user)
        self.assertEqual([card['title'] for card in self.cards()], ['Shown'])
