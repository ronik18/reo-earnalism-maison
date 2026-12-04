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
