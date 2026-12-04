"""Library cards say when an edition is a labelled translation, and when an original also has one."""
import io
import re
import tempfile

from django.core.management import call_command
from django.test import TestCase, override_settings

from library.models import Edition

EN = '20000000-0000-4000-8000-000000000001'
BN = '20000000-0000-4000-8000-000000000002'


@override_settings(LOCAL=True, MAISON_LOCAL_FIXTURES=True, FREE_ACCESS_ENABLED=True)
class CardTranslationMarkTests(TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory(); self.addCleanup(directory.cleanup)
        media = override_settings(MEDIA_ROOT=directory.name); media.enable(); self.addCleanup(media.disable)
        call_command('seed_local_pilot', stdout=io.StringIO())

    def card(self, edition, locale='en', path='explore'):
        html = self.client.get(f'/{locale}/{path}/?content_locale={"en" if edition == EN else "bn"}').content.decode()
        match = re.search(r'<li data-edition-id="%s">(.*?)</li>' % edition, html, re.S)
        self.assertIsNotNone(match, 'the card is listed')
        return match.group(1)

    def translate(self, method='ai', credit=''):
        Edition.objects.filter(pk=EN).update(translated_from_id=BN, translation_method=method, translation_credit=credit)

    def test_cards_carry_no_translation_note_without_a_translation(self):
        self.assertNotIn('AI translation', self.card(EN))
        self.assertNotIn('Also in', self.card(BN))

    def test_an_ai_translation_card_is_labelled(self):
        self.translate()
        self.assertIn('<span class="lib-xl">AI translation</span>', self.card(EN))

    def test_an_editor_revised_translation_card_credits_the_editor(self):
        self.translate('ai_edited', 'Asha Rao')
        self.assertIn('Translated with AI, edited by Asha Rao', self.card(EN))

    def test_the_original_card_says_it_is_also_available_in_english(self):
        self.translate()
        self.assertIn('<span class="lib-xl">Also in English</span>', self.card(BN))

    def test_no_also_in_note_when_the_translation_is_not_live(self):
        self.translate()
        Edition.objects.filter(pk=EN).update(live_revision=None)
        self.assertNotIn('Also in', self.card(BN))
