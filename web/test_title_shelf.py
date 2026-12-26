"""Book page "More on the shelf": the published catalogue minus this edition; drafts and hidden titles never appear."""
import io
import re
import tempfile

from django.core.management import call_command
from django.test import TestCase, override_settings

from unittest import mock

from library.models import Edition, Rights
from web.views import shelf_after

EN = "20000000-0000-4000-8000-000000000001"
BN = "20000000-0000-4000-8000-000000000002"


class TitleShelfTests(TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory(); self.addCleanup(directory.cleanup)
        override = override_settings(MEDIA_ROOT=directory.name, MAISON_LOCAL_FIXTURES=True, LOCAL=True, PUBLIC_BASE_URL="https://theearnalism.com")
        override.enable(); self.addCleanup(override.disable)
        call_command("seed_local_pilot", stdout=io.StringIO())

    def page(self, edition=EN, locale="en"):
        response = self.client.get(f"/{locale}/titles/{edition}/")
        self.assertEqual(response.status_code, 200)
        return response.content.decode()

    def shelf(self, html):
        return html.split('class="bk-row6"', 1)[1].split("</ul>", 1)[0] if 'class="bk-row6"' in html else ""

    def test_other_edition_listed_and_current_excluded(self):
        html = self.page(EN)
        shelf = self.shelf(html)
        self.assertIn('class="bk-shelf"', html)
        self.assertIn(f"/en/titles/{BN}/", shelf)
        self.assertNotIn(f"/en/titles/{EN}/", shelf)
        self.assertIn('loading="lazy"', shelf)
        self.assertRegex(shelf, r'width="\d+" height="\d+"')
        self.assertIn("More on the shelf", html)

    def test_each_book_shelf_starts_after_it_and_every_title_is_linked(self):
        cards = [{"edition_id": str(number)} for number in range(9)]
        linked = {card["edition_id"]: 0 for card in cards}
        for here in range(9):
            shelf = shelf_after(cards, str(here))[:6]
            self.assertEqual([card["edition_id"] for card in shelf], [str((here + step) % 9) for step in range(1, 7)])
            for card in shelf:
                linked[card["edition_id"]] += 1
        self.assertEqual(set(linked.values()), {6})
        # A draft that is not in the catalogue yet keeps the first six.
        self.assertEqual(shelf_after(cards, "draft")[:6], cards[:6])

    def test_the_translation_has_its_own_place_and_is_not_repeated_on_the_shelf(self):
        Edition.objects.filter(pk=EN).update(translated_from=BN, translation_method="ai")
        with override_settings(MAISON_DESIGN="tt"):
            html = self.page(EN)
        shelf = html.split('class="tt-bk__more"', 1)[1].split("</ul>", 1)[0] if 'class="tt-bk__more"' in html else ""
        self.assertIn(f"/en/titles/{BN}/", html)
        self.assertNotIn(f"/en/titles/{BN}/", shelf)

    def test_bengali_heading_and_language_marks(self):
        from web.i18n import STRINGS
        self.assertEqual(STRINGS["more_on_shelf"][1], "তাকে আরও")
        self.assertEqual(STRINGS["title_length"][1], "দৈর্ঘ্য")
        self.assertRegex(self.shelf(self.page(EN)), r'<span class="bk-t" lang="bn">')
        self.assertRegex(self.shelf(self.page(BN)), r'<span class="bk-t" lang="en">')

    def test_section_hidden_when_nothing_else_is_published(self):
        Edition.objects.filter(pk=BN).update(live_revision=None)
        html = self.page(EN)
        self.assertNotIn('class="bk-shelf"', html)

    def test_unpublished_edition_never_leaks(self):
        other = Edition.objects.get(pk=BN)
        title = other.live_revision.title
        Edition.objects.filter(pk=BN).update(live_revision=None)
        self.assertNotIn(title, self.shelf(self.page(EN)))
        self.assertNotIn(f"/en/titles/{BN}/", self.page(EN))

    def test_length_is_a_definition_row(self):
        html = self.page(EN)
        self.assertRegex(html, r"<dt>Length</dt><dd class=\"fine title-length\">\d+ min · \d+ parts?</dd>")
        self.assertIn("<dt>Edition language</dt>", html)

    def test_title_not_cleared_for_the_territory_is_absent_and_present_where_cleared(self):
        Rights.objects.filter(revision__edition__pk=EN).update(territories=["*"])
        Rights.objects.filter(revision__edition__pk=BN).update(territories=["SG"])
        with mock.patch("web.views.trusted_territory", return_value="IN"):
            self.assertNotIn(f"/en/titles/{BN}/", self.page(EN))
        with mock.patch("web.views.trusted_territory", return_value="SG"):
            self.assertIn(f"/en/titles/{BN}/", self.shelf(self.page(EN)))
