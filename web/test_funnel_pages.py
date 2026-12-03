"""First-party funnel counting, page side: declared page events, Play story attribution, the privacy notice and its control.

Plan docs/superpowers/plans/2026-11-29-first-party-funnel-analytics.md Tasks 8 and 10 as adapted by
docs/superpowers/plans/2026-12-03-pipeline-scale-and-behaviour.md Task 2: no carousel and no card field;
`format_switched` fires on the Play story button (format = the mode the player opens in: listen = Audio only,
watch = Film); `play_mode_changed` comes from the player island.
"""
import io
import json
import re
import tempfile
from unittest import mock

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import TestCase, override_settings

from library import test_audio_preview as preview_fixtures

from .test_play_story import PlayFixture

SEED_EDITION = '20000000-0000-4000-8000-000000000001'
SEED_UNIT = '40000000-0000-4000-8000-000000000001'
PAGE = re.compile(r'<script id="funnel-page" type="application/json">(.*?)</script>', re.S)
META = re.compile(r'<meta name="maison-funnel" content="(on|off)">')


def page_events(response):
    found = PAGE.search(response.content.decode())
    return json.loads(found.group(1))['events'] if found else None


def meta(response):
    found = META.search(response.content.decode())
    return found.group(1) if found else None


def funnel_links(response):
    """(event, title, format) for every element that carries the funnel click attributes."""
    html = response.content.decode()
    rows = []
    for tag in re.findall(r'<a [^>]*data-funnel-event="[^"]*"[^>]*>', html):
        rows.append(tuple(re.search(rf'data-funnel-{name}="([^"]*)"', tag).group(1) for name in ('event', 'title', 'format')))
    return rows


class SeedFixture:
    @classmethod
    def setUpClass(cls):
        cls.media = tempfile.TemporaryDirectory(prefix='maison-funnel-pages-')
        cls.override = override_settings(MEDIA_ROOT=cls.media.name, MAISON_LOCAL_FIXTURES=True)
        cls.override.enable()
        super().setUpClass()

    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        cls.override.disable()
        cls.media.cleanup()

    @classmethod
    def setUpTestData(cls):
        call_command('seed_local_pilot', stdout=io.StringIO())
        cls.user = get_user_model().objects.create_user('funnel-pages@example.test', 'A-strong-local-password-47', is_verified=True)

    def login(self):
        self.client.get('/en/sign-in/')
        data = {'email': self.user.email, 'password': 'A-strong-local-password-47', 'return_to': '/en/vault/',
                'password_purpose_consent': 'on', 'password_purpose_version': 'password-account-v1'}
        if settings.CSRF_COOKIE_NAME in self.client.cookies:
            data['csrfmiddlewaretoken'] = self.client.cookies[settings.CSRF_COOKIE_NAME].value
        self.assertEqual(self.client.post('/en/sign-in/', data).status_code, 302)


class PageEventTests(SeedFixture, TestCase):
    def test_title_page_emits_title_viewed(self):
        response = self.client.get(f'/en/titles/{SEED_EDITION}/')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(page_events(response), [{'event': 'title_viewed', 'title': SEED_EDITION}])

    def test_title_page_by_slug_still_names_the_edition_uuid(self):
        response = self.client.get('/en/titles/river-notebook-en/')
        self.assertEqual(page_events(response), [{'event': 'title_viewed', 'title': SEED_EDITION}])

    def test_guest_reader_emits_preview_started_read(self):
        response = self.client.get(f'/en/read/{SEED_EDITION}/{SEED_UNIT}/')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(page_events(response), [{'event': 'preview_started', 'title': SEED_EDITION, 'format': 'read'}])

    def test_member_reader_emits_chapter_started_read(self):
        from library import services
        self.login()
        with mock.patch.object(services, 'PREVIEW_MIN_WORDS', 60):
            response = self.client.get(f'/en/read/{SEED_EDITION}/{SEED_UNIT}/')
        self.assertContains(response, '"preview": false')
        self.assertEqual(page_events(response), [{'event': 'chapter_started', 'title': SEED_EDITION, 'format': 'read'}])

    def test_no_card_or_extra_field_is_ever_declared(self):
        for path in (f'/en/titles/{SEED_EDITION}/', f'/en/read/{SEED_EDITION}/{SEED_UNIT}/?from=c1'):
            for row in page_events(self.client.get(path)):
                self.assertLessEqual(set(row), {'event', 'title', 'format'})

    def test_pages_without_counted_events_declare_none(self):
        for path in ('/en/', '/en/explore/', '/en/privacy/', '/en/pass/'):
            response = self.client.get(path)
            self.assertEqual(response.status_code, 200, path)
            self.assertIsNone(page_events(response), path)
            self.assertEqual(meta(response), 'on', path)

    def test_meta_is_on_by_default_and_json_is_data_only(self):
        response = self.client.get(f'/en/titles/{SEED_EDITION}/')
        self.assertEqual(meta(response), 'on')
        self.assertNotRegex(response.content.decode(), r'<script id="funnel-page"[^>]*>(?!\{"events")')

    def test_paused_territory_page_meta_is_off_and_declares_no_events(self):
        with override_settings(MAISON_FUNNEL_PAUSED_TERRITORIES=('IN',)):
            title = self.client.get(f'/en/titles/{SEED_EDITION}/')
            reader = self.client.get(f'/en/read/{SEED_EDITION}/{SEED_UNIT}/')
        for response in (title, reader):
            self.assertEqual(response.status_code, 200)
            self.assertEqual(meta(response), 'off')
            self.assertIsNone(page_events(response))

    def test_territory_outside_the_service_list_is_not_paused(self):
        with override_settings(MAISON_FUNNEL_PAUSED_TERRITORIES=('GB',)), mock.patch('web.views.trusted_territory', return_value='ZZ'):
            self.assertEqual(meta(self.client.get(f'/en/titles/{SEED_EDITION}/')), 'on')

    def test_pages_set_no_new_cookie_for_guests(self):
        for path in (f'/en/titles/{SEED_EDITION}/', f'/en/read/{SEED_EDITION}/{SEED_UNIT}/'):
            response = self.client.get(path)
            self.assertNotIn('Set-Cookie', response.headers, path)
            self.assertEqual(len(response.cookies), 0, path)

    def test_a_draft_edition_declares_no_events(self):
        from library.models import Edition
        Edition.objects.filter(pk=SEED_EDITION).update(live_revision=None)
        response = self.client.get(f'/en/read/{SEED_EDITION}/{SEED_UNIT}/')
        if response.status_code == 200:
            self.assertIsNone(page_events(response))


class PlayAttributionTests(PlayFixture, TestCase):
    """The Play story buttons carry format_switched with the mode the player will open in."""

    def title_links(self, path=None):
        response = self.client.get(path or f'/en/titles/{self.edition.pk}/')
        self.assertEqual(response.status_code, 200)
        return response, funnel_links(response)

    def test_member_title_page_play_story_is_listen_when_only_audio_is_ready(self):
        _, links = self.title_links()
        self.assertEqual(links, [('format_switched', str(self.edition.pk), 'listen')])

    def test_the_funnel_link_is_the_play_story_link_itself(self):
        response, links = self.title_links()
        self.assertEqual(len(links), 1)
        self.assertRegex(response.content.decode(), rf'<a class="button secondary" href="/en/play/{self.edition.pk}/"[^>]*data-funnel-event="format_switched"')

    def test_reader_format_switch_carries_data_funnel(self):
        response = self.client.get(f'/en/read/{self.edition.pk}/{self.unit.pk}/')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(funnel_links(response), [('format_switched', str(self.edition.pk), 'listen')])

    def test_signed_out_title_page_without_sample_signs_in_and_still_counts_listen(self):
        self.client.logout()
        response, links = self.title_links()
        self.assertIn('/en/sign-in/', response.content.decode())
        self.assertEqual(links, [('format_switched', str(self.edition.pk), 'listen')])

    def test_preview_ending_play_link_carries_data_funnel_and_bootstrap_format(self):
        self.client.logout()
        response = self.client.get(f'/en/read/{self.edition.pk}/{self.unit.pk}/')
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.context['bootstrap'].get('formats', {}).get('play'))
        self.assertEqual(response.context['bootstrap']['play_funnel_format'], 'listen')
        self.assertEqual(funnel_links(response), [('format_switched', str(self.edition.pk), 'listen')])

    def test_play_page_declares_no_page_events(self):
        # The player island sends play_mode_changed itself, on a manual switch only.
        self.assertIsNone(page_events(self.client.get(self.path)))


class PlayFilmAttributionTests(PlayFixture, TestCase):
    with_film = True

    def test_member_title_page_defaults_to_film_so_the_format_is_watch(self):
        links = funnel_links(self.client.get(f'/en/titles/{self.edition.pk}/'))
        self.assertEqual(links, [('format_switched', str(self.edition.pk), 'watch')])

    def test_remembered_audio_mode_is_counted_as_listen(self):
        prefs = self.prefs()
        prefs.play_mode = 'audio'
        prefs.save()
        links = funnel_links(self.client.get(f'/en/titles/{self.edition.pk}/'))
        self.assertEqual(links, [('format_switched', str(self.edition.pk), 'listen')])

    def test_low_data_member_is_counted_as_listen(self):
        prefs = self.prefs()
        prefs.low_data_mode = True
        prefs.save()
        links = funnel_links(self.client.get(f'/en/titles/{self.edition.pk}/'))
        self.assertEqual(links, [('format_switched', str(self.edition.pk), 'listen')])

    def test_reader_switch_uses_the_initial_mode_from_its_bootstrap(self):
        response = self.client.get(f'/en/read/{self.edition.pk}/{self.unit.pk}/')
        self.assertEqual(response.context['format_switch'][0]['initial_mode'], 'film')
        self.assertEqual(funnel_links(response), [('format_switched', str(self.edition.pk), 'watch')])

    def test_signed_out_both_modes_ready_is_not_yet_known_so_listen(self):
        self.client.logout()
        links = funnel_links(self.client.get(f'/en/titles/{self.edition.pk}/'))
        self.assertEqual(links, [('format_switched', str(self.edition.pk), 'listen')])


class AudioPreviewPageTests(TestCase):
    def setUp(self):
        preview_fixtures.PublicAudioPreviewTests.setUp(self)

    def test_audio_preview_emits_preview_started_listen(self):
        response = self.client.get(f'/en/play/{self.revision.edition_id}/preview/')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(page_events(response), [{'event': 'preview_started', 'title': str(self.revision.edition_id), 'format': 'listen'}])
        self.assertEqual(meta(response), 'on')

    def test_title_page_play_story_is_the_sample_and_counts_listen(self):
        response = self.client.get(f'/en/titles/{self.revision.edition_id}/')
        self.assertEqual(funnel_links(response), [('format_switched', str(self.revision.edition_id), 'listen')])


class PrivacyNoticeTests(TestCase):
    def privacy(self):
        return self.client.get('/en/privacy/').content.decode()

    def test_privacy_page_has_visit_counting_section(self):
        html = self.privacy()
        self.assertIn('<h2>Visit counting</h2>', html)
        for phrase in ('Earnalism counts how often title pages, free previews, sign-ins, finished previews or chapters and switches to Listen or Watch happen',
                       'Only these totals are kept, in Earnalism&#x27;s own database', 'no outside analytics service is used',
                       'Global Privacy Control or Do Not Track, nothing is counted',
                       'You can also turn counting off for this browser on this page'):
            self.assertIn(phrase, html)

    def test_privacy_page_has_opt_out_button_and_status_region(self):
        html = self.privacy()
        self.assertRegex(html, r"""<button type="button" id="funnel-opt-out" aria-pressed="false"[^>]*>Don(?:'|&#x27;)t count my visits</button>""")
        self.assertRegex(html, r'<p id="funnel-opt-out-status" role="status"[^>]*></p>')
        self.assertLess(html.index('Visit counting</h2>'), html.index('id="funnel-opt-out"'))

    def test_opt_out_control_has_no_inline_script_or_style(self):
        html = self.privacy()
        control = html[html.index('id="funnel-opt-out"') - 80:html.index('id="funnel-opt-out-status"') + 120]
        self.assertNotIn('onclick', control)
        self.assertNotIn('style=', control)

    def test_old_analytics_sentence_replaced(self):
        html = self.privacy()
        self.assertNotIn('Optional analytics and marketing require their separate preferences', html)
        self.assertIn('Optional person-level analytics and marketing email require their separate preferences.', html)
        self.assertIn('The visit totals described under &quot;Visit counting&quot; are not person-level analytics.', html)

    def test_privacy_page_sets_no_cookie_for_guests(self):
        self.assertEqual(len(self.client.get('/en/privacy/').cookies), 0)

    def test_gb_notice_mentions_statistical_exception_and_objection(self):
        body = ' '.join(s['body'] for s in settings.TERRITORY_NOTICES['GB']['sections'])
        for phrase in ('exception for statistical purposes in the Privacy and Electronic Communications Regulations',
                       'Data (Use and Access) Act 2025', 'Global Privacy Control, Do Not Track or the "Don\'t count my visits" control'):
            self.assertIn(phrase, body)
        heading = [s['heading'] for s in settings.TERRITORY_NOTICES['GB']['sections']]
        self.assertIn('Visit counting in the United Kingdom', heading)
