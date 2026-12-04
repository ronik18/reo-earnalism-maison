"""Reader: toolbar sits on the desk, comfort opens beside the page, labels are human, scroll view has an eyebrow."""
from pathlib import Path

from django.conf import settings
from django.test import SimpleTestCase

ROOT = Path(settings.BASE_DIR)


class ReaderRedesignTests(SimpleTestCase):
    def css(self):
        return (ROOT / 'static/maison/bf/reader.css').read_text()

    def test_book_toolbar_is_not_a_cloth_band(self):
        css = self.css()
        self.assertIn('body.rd-view-book .reader-toolbar.room-evening{background:transparent;border-bottom:0', css)

    def test_comfort_opens_beside_the_page_on_wide_screens(self):
        css = self.css()
        self.assertRegex(css, r'@media \(min-width:768px\)\{[^@]*dialog\.rd-comfort\{inset:84px 24px auto auto')
        self.assertIn('dialog.rd-comfort::backdrop{background:transparent}', css)

    def test_comfort_labels_are_human(self):
        tsx = (ROOT / 'client/reader.tsx').read_text()
        self.assertNotIn('"Source Serif 4"', tsx.split('comfort-segment')[1][:400])
        self.assertIn('label("face_serif", "Serif"', tsx)
        self.assertIn('* 100)}%', tsx)

    def test_scroll_view_has_an_eyebrow_and_book_view_hides_it(self):
        html = (ROOT / 'templates/web/reader.html').read_text()
        self.assertIn('class="rd-eyebrow"', html)
        self.assertIn('body.rd-view-book .rd-eyebrow{position:absolute', self.css())


import io
import tempfile

from django.core.management import call_command
from django.test import TestCase

from library.models import Paragraph, Unit
from reader.test_journey import prepare_reader_package
from web.test_play_story import PlayFixture


class ChapterNumeralTests(PlayFixture, TestCase):
    extra_units = 0

    def before_publish(self):
        for n in range(self.extra_units):
            unit = Unit.objects.create(revision=self.revision, ordinal=self.unit.ordinal + n + 1, title=f"Chapter {n + 2}")
            rows = [Paragraph.objects.create(unit=unit, ordinal=1, text="More text for the chapter.")]
            prepare_reader_package(unit, rows).save()

    def read(self, ordinal):
        unit = self.revision.units.get(ordinal=ordinal)
        response = self.client.get(f"/en/read/{self.edition.pk}/{unit.pk}/")
        self.assertEqual(response.status_code, 200)
        return response.content.decode()


class ChapterNumeralMultiTests(ChapterNumeralTests):
    extra_units = 2

    def test_second_of_three_chapters_opens_with_a_roman_numeral(self):
        html = self.read(self.unit.ordinal + 1)
        self.assertIn('class="rd-numeral" aria-hidden="true"', html)
        self.assertIn(">II<", html)


class ChapterNumeralSingleTests(ChapterNumeralTests):
    def test_single_chapter_story_has_no_numeral(self):
        self.assertNotIn("rd-numeral", self.read(self.unit.ordinal))


class ChapterNumeralHelperTests(TestCase):
    def test_numeral_helper(self):
        from web.views import chapter_numeral_for
        self.assertEqual([chapter_numeral_for(n) for n in (1, 4, 9, 14, 40)], ["I", "IV", "IX", "XIV", "XL"])
        self.assertEqual(chapter_numeral_for(12, "bn"), "১২")
        self.assertEqual(chapter_numeral_for(0), "")


class FilmControlsStyleTests(TestCase):
    def test_film_transport_is_styled_and_touch_sized(self):
        css = open("static/maison/bf/player.css", encoding="utf-8").read()
        self.assertIn(".pl .pl-filmbar", css)
        self.assertIn("min-height:44px", css.split(".pl .pl-filmbar .pl-cc")[1].split("}")[0])
