"""Text the built client draws carries the language of its own script: a note waiting on the device, and an offer's
name and terms. Each is read on the present design, with the real client on the real page.

Run: ``python manage.py test integration_tests.test_drawn_language`` after ``npm run build``.
"""
import json
import uuid
from datetime import timedelta
from unittest.mock import patch

from django.test import override_settings
from django.utils import timezone

from integration_tests.browser import BrowserTestCase
from library.models import Edition, Paragraph, Revision, Rights, Unit, Work
from library.services import paragraph_dto, prepare_reader_package
from web.tt_testing import BENGALI

BENGALI_NOTE, ENGLISH_NOTE = 'আবার পড়ব', 'Read this again'
OFFERS = [{'offer_id': str(uuid.uuid4()), 'version': 1, 'name': name, 'terms_summary': terms, 'terms_version': 't1', 'availability': 'available',
           'price': {'amount_minor': 9900, 'currency': 'INR'}, 'auto_renews': False}
          for name, terms in (('ষাট দিনের পাস', 'ষাট দিন পড়া যাবে।'), ('Sixty day pass', 'Read for sixty days.'))]
EXPECTED = [['ষাট দিনের পাস', 'bn'], ['ষাট দিন পড়া যাবে।', 'bn'], ['Sixty day pass', 'en'], ['Read for sixty days.', 'en']]
MARKS = "nodes => nodes.map(node => [node.textContent, node.getAttribute('lang')])"


def offer_list(route):
    route.fulfill(status=200, content_type='application/json', body=json.dumps({'items': OFFERS, 'next_cursor': None}))


@override_settings(MAISON_DESIGN='bf', FREE_ACCESS_ENABLED=True)
class QueuedNoteLanguageBrowserTests(BrowserTestCase):
    def test_a_note_waiting_on_the_device_is_marked_with_its_own_language(self):
        context, page = self.open()
        self.sign_in(page)
        page.goto(f'/en/read/{BENGALI}/')
        page.wait_for_selector('#annotate-selection:enabled')
        context.set_offline(True)
        for note in (BENGALI_NOTE, ENGLISH_NOTE):
            page.click('#annotate-selection')
            page.fill('#note-text', note)
            page.click('#annotation-form button[type=submit]')
            page.wait_for_selector(f'.pending-note:has-text("{note}")')
        # Beside the reader's status line, and in the list of what can be retried or deleted.
        self.assertEqual(page.eval_on_selector_all('#reader-status .pending-note>span', MARKS),
                         [[BENGALI_NOTE, 'bn'], [ENGLISH_NOTE, 'en']])
        kept = 'article:has(>.actions>button:text-is("Export note"))>p:first-child'
        page.wait_for_selector(f'{kept} >> nth=1')
        self.assertEqual(page.eval_on_selector_all(kept, MARKS), [[BENGALI_NOTE, 'bn'], [ENGLISH_NOTE, 'en']])

        # The server turns both down, so they can be edited: the text in the field is still the note.
        def refuse(route):
            operations = route.request.post_data_json['operations']
            route.fulfill(status=200, content_type='application/json', body=json.dumps({'results': [
                {'operation_id': each['operation_id'], 'outcome': 'rejected', 'problem': {'code': 'validation_error'}} for each in operations]}))
        page.route('**/api/v1/me/sync', refuse)
        context.set_offline(False)
        page.wait_for_selector('button:text-is("Edit note") >> nth=1')
        for index in (0, 1):
            page.click(f'button:text-is("Edit note") >> nth={index}')
        self.assertEqual(page.eval_on_selector_all('article>form textarea', "nodes => nodes.map(node => [node.value, node.getAttribute('lang')])"),
                         [[BENGALI_NOTE, 'bn'], [ENGLISH_NOTE, 'en']])


@override_settings(MAISON_DESIGN='bf', FREE_ACCESS_ENABLED=False)
class OfferLanguageBrowserTests(BrowserTestCase):
    """The offers are the browser's own answer to the client's question: only how they are drawn is under test."""

    def test_the_pass_page_marks_each_offer_with_its_own_language(self):
        # A closed market in which something can still be bought is one of the two states that list offers.
        market = {'market': 'IN', 'market_state': 'closed', 'market_prices': None, 'qualifier': False, 'residence': None,
                  'residence_options': [], 'subscription_running': False}
        with patch('web.views.pass_market', side_effect=lambda request: dict(market)), \
                patch('web.views._purchasable_offer_exists', return_value=True):
            _, page = self.open()
            self.sign_in(page)
            page.route('**/api/v1/commerce/offers', offer_list)
            page.goto('/en/pass/')
            page.wait_for_selector('.offer-card >> nth=1')
            self.assertEqual(page.eval_on_selector_all('.offer-card>h2, .offer-card>h2+p', MARKS), EXPECTED)

    def test_the_end_of_a_preview_marks_each_offer_with_its_own_language(self):
        edition = self.paid_story()
        _, page = self.open()
        self.sign_in(page)
        page.route('**/api/v1/commerce/offers', offer_list)
        page.goto(f'/en/read/{edition.pk}/')
        page.click('.preview-boundary button')
        page.wait_for_selector('.media-sheet li >> nth=1')
        self.assertEqual(page.eval_on_selector_all('.media-sheet li>strong, .media-sheet li>p', MARKS), EXPECTED)

    def paid_story(self):
        """A live story a member has to pay for, with a free preview of its first paragraph."""
        now = timezone.now()
        work = Work.objects.create(slug='paid-story', title='A paid story', house='golpo', creators=['A Writer'])
        edition = Edition.objects.create(work=work, slug='paid-story-en', locale='en')
        revision = Revision.objects.create(edition=edition, title=work.title, access_policy={'reader': 'paid'})
        unit = Unit.objects.create(revision=revision, ordinal=1, title='One')
        paragraphs = [Paragraph.objects.create(unit=unit, ordinal=number, text='A short line. ' * 20) for number in (1, 2)]
        prepare_reader_package(unit, paragraphs).save()
        revision.preview = [paragraph_dto(paragraphs[0])]
        for action in ('read', 'preview'):
            Rights.objects.create(revision=revision, format='reader', action=action, territories=['IN'], starts_at=now - timedelta(days=1),
                                  ends_at=now + timedelta(days=30), approved=True, test_only=True)
        revision.state, revision.published_at = 'live', now
        revision.save()
        edition.live_revision = revision
        edition.save()
        return edition
