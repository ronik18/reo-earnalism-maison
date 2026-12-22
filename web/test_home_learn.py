"""The home page context carries up to six published learning tracks with their edition covers."""
import io
import re
import tempfile

from django.conf import settings
from django.core.management import call_command
from django.http import HttpRequest
from django.test import TestCase, override_settings
from django.urls import reverse

from accounts.services import bind_device
from learning.models import Lesson, Track
from library.models import Edition

EN = '20000000-0000-4000-8000-000000000001'
BN = '20000000-0000-4000-8000-000000000002'


def sign_in(client, user):
    """Sign the test client in as `user` on a bound device.

    force_login alone is not enough: DeviceSessionMiddleware signs out a session whose
    browser does not hold the device cookie, and the page is then rendered for a guest.
    """
    client.force_login(user)
    request = HttpRequest()
    request.session = client.session
    bind_device(request, user)
    request.session.save()
    client.cookies[getattr(settings, 'DEVICE_COOKIE_NAME', '__Host-earnalism_device')] = request._maison_device_cookie


@override_settings(LOCAL=True, MAISON_LOCAL_FIXTURES=True, FREE_ACCESS_ENABLED=True)
class HomeLearnCardsTests(TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory(); self.addCleanup(directory.cleanup)
        media = override_settings(MEDIA_ROOT=directory.name); media.enable(); self.addCleanup(media.disable)
        call_command('seed_local_pilot', stdout=io.StringIO())
        # The pilot seeds two interview tracks; these tests control the whole set.
        Track.objects.update(published=False)

    def track(self, title, lessons=1, **extra):
        values = dict(locale='en', kind='learning', description='Fixture', access='free', published=True)
        values.update(extra)
        track = Track.objects.create(title=title, **values)
        for ordinal in range(1, lessons + 1):
            Lesson.objects.create(track=track, title=f'Lesson {ordinal}', ordinal=ordinal)
        return track

    def cards(self):
        response = self.client.get('/en/')
        self.assertEqual(response.status_code, 200)
        return response.context['learn_cards']

    def test_a_published_free_track_carries_its_edition_cover(self):
        track = self.track('Reading with covers', lessons=2, edition=Edition.objects.get(pk=EN))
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
        sign_in(self.client, user)
        response = self.client.get('/en/')
        self.assertEqual(response.status_code, 200)
        # The page must be the member's own, or this is only the guest test again.
        body = re.search(r'<body\b[^>]*>', response.content.decode()).group(0)
        self.assertIn('data-member="true"', body)
        self.assertIn(f'data-member-id="{user.public_id}"', body)
        self.assertEqual([card['title'] for card in response.context['learn_cards']], ['Shown'])

    def test_a_paid_track_and_a_track_without_lessons_are_left_out(self):
        self.track('Shown')
        self.track('Paid series', access='paid')
        self.track('Empty series', lessons=0)
        self.assertEqual([card['title'] for card in self.cards()], ['Shown'])

    def test_paid_and_empty_tracks_do_not_use_up_the_six_places(self):
        for number in range(6):
            self.track(f'A paid {number}', access='paid')
        for number in range(6):
            self.track(f'B empty {number}', lessons=0)
        self.track('Z free')
        self.assertEqual([card['title'] for card in self.cards()], ['Z free'])

    def test_interview_tracks_are_not_shown_even_when_they_sort_first(self):
        for number in range(7):
            self.track(f'A interview {number}', kind='sde_interview')
        self.track('Zeta reading')
        self.assertEqual([card['title'] for card in self.cards()], ['Zeta reading'])


@override_settings(LOCAL=True, MAISON_LOCAL_FIXTURES=True, FREE_ACCESS_ENABLED=True)
class HomeLearnShelfTests(TestCase):
    """The rendered home page carries the learning shelf, honestly: reading guides, no video claims."""

    def setUp(self):
        directory = tempfile.TemporaryDirectory(); self.addCleanup(directory.cleanup)
        media = override_settings(MEDIA_ROOT=directory.name); media.enable(); self.addCleanup(media.disable)
        call_command('seed_local_pilot', stdout=io.StringIO())
        Track.objects.update(published=False)

    def track(self, title, lessons=1, **extra):
        values = dict(locale='en', kind='learning', description='Fixture', access='free', published=True)
        values.update(extra)
        track = Track.objects.create(title=title, **values)
        for ordinal in range(1, lessons + 1):
            Lesson.objects.create(track=track, title=f'Lesson {ordinal}', ordinal=ordinal)
        return track

    def html(self):
        response = self.client.get('/en/')
        self.assertEqual(response.status_code, 200)
        return response.content.decode()

    def section(self, html):
        start = html.index('id="h-learn"')
        return html[html.rindex('<section', 0, start):html.index('</section>', start)]

    def test_the_shelf_sits_between_the_ways_and_the_steps(self):
        html = self.html()
        self.assertLess(html.index('id="h-ways"'), html.index('id="h-learn"'))
        self.assertLess(html.index('id="h-learn"'), html.index('id="h-steps"'))
        section = self.section(html)
        self.assertIn('class="bfh-band bfh-learn"', section)
        self.assertIn('aria-labelledby="h-learn"', section)
        self.assertIn('Learning series', section)
        self.assertIn('Learn one idea at a time.', section)

    def test_each_card_links_to_its_track_with_count_free_tag_and_language(self):
        english = self.track('Reading with covers', lessons=2, edition=Edition.objects.get(pk=EN))
        bengali = self.track('বাংলা পাঠ', locale='bn')
        section = self.section(self.html())
        self.assertIn(f'href="{reverse("web:track", args=["en", english.pk])}"', section)
        self.assertIn(f'href="{reverse("web:track", args=["en", bengali.pk])}"', section)
        self.assertIn('2 lessons', section)
        self.assertIn('1 lesson<', section)
        self.assertIn('Free', section)
        self.assertIn('Bengali', section)
        self.assertIn('English', section)
        self.assertIn('<span class="t" lang="bn">বাংলা পাঠ</span>', section)
        self.assertIn('<ul class="bfh-learn-row" tabindex="0" aria-label="Learning series, scrolls sideways on small screens">', section)

    def test_a_cover_uses_the_reserved_two_by_three_box(self):
        self.track('Reading with covers', edition=Edition.objects.get(pk=EN))
        section = self.section(self.html())
        self.assertIn('width="320" height="480" loading="lazy" decoding="async"', section)
        self.assertNotIn('bfh-ph', section)

    def test_a_track_without_a_cover_gets_the_typographic_placeholder(self):
        self.track('No cover yet')
        section = self.section(self.html())
        self.assertIn('bfh-ph', section)
        self.assertIn('No cover yet', section)
        self.assertNotIn('<img', section)

    def test_the_shelf_makes_no_video_claims(self):
        self.track('Reading with covers', edition=Edition.objects.get(pk=EN))
        text = re.sub(r'<[^>]+>', ' ', self.section(self.html())).lower()
        for word in ('play', 'video', 'watch', 'minutes', 'rating'):
            self.assertNotIn(word, text)

    def test_a_title_with_markup_is_escaped(self):
        self.track('<script>alert(1)</script> & more')
        section = self.section(self.html())
        self.assertNotIn('<script>alert(1)</script>', section)
        self.assertIn('&lt;script&gt;alert(1)&lt;/script&gt; &amp; more', section)

    def test_the_intro_and_the_learn_way_do_not_overclaim(self):
        html = self.html()
        self.assertIn('Free reading guides. Pick a series and take it one lesson at a time.', html)
        self.assertNotIn('free to start', html)
        self.assertIn('Reading guides that take you through a classic one lesson at a time, with notes and a quick check. Video lessons are on the way.', html)
        self.assertNotIn('Knowledge series of short video lessons', html)
        way = html[html.index('<small>03</small>'):]
        way = way[:way.index('</div>')]
        self.assertIn(f'href="{reverse("web:learn", args=["en"])}">See the learning series</a>', way)

    def test_the_see_every_series_link_goes_to_the_learn_page(self):
        self.track('Shown')
        section = self.section(self.html())
        self.assertIn(f'href="{reverse("web:learn", args=["en"])}"', section)
        self.assertIn('See every series', section)

    def test_more_than_six_tracks_show_six_cards(self):
        for number in range(8):
            self.track(f'Series {number}')
        section = self.section(self.html())
        self.assertEqual(section.count('class="bfh-learn-card"'), 6)

    def test_no_tracks_shows_the_arriving_soon_state_with_two_placeholders(self):
        section = self.section(self.html())
        self.assertIn('bfh-learn-soon', section)
        self.assertIn('Learning series · Arriving soon', section)
        self.assertEqual(section.count('class="bfh-learn-card"'), 0)
        self.assertEqual(section.count('bfh-learn-ghost'), 2)
        self.assertIn(f'href="{reverse("web:learn", args=["en"])}"', section)

    def test_interview_tracks_alone_leave_the_arriving_soon_state(self):
        self.track('Interview prep', kind='sde_interview')
        section = self.section(self.html())
        self.assertIn('Arriving soon', section)
        self.assertNotIn('Interview prep', section)

    def test_the_steps_eyebrow_names_video_lessons_not_the_series_above(self):
        html = self.html()
        self.assertIn('Video lessons · Coming soon', html)
        self.assertNotIn('Knowledge series · Coming soon', html)
