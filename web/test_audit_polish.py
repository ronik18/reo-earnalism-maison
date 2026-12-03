"""Pixel-audit fixes: title cover is not cropped, Pass eyebrow is gold, mini-player clears the home indicator."""
from pathlib import Path

from django.conf import settings
from django.test import SimpleTestCase

BF = Path(settings.BASE_DIR) / 'static/maison/bf'


class AuditPolishTests(SimpleTestCase):
    def test_cover_overrides_legacy_title_art_caps(self):
        css = (BF / 'book.css').read_text()
        self.assertIn('.bk .bk-art.title-art{max-width:none;max-height:none;height:auto;padding:0', css)
        self.assertIn('.bk .bk-art.title-art img{max-height:none', css)

    def test_facts_stack_on_phones(self):
        css = (BF / 'book.css').read_text()
        self.assertRegex(css, r'@media \(max-width:600px\)\{[^@]*\.bk \.bk-dl\{grid-template-columns:1fr')

    def test_pass_eyebrow_beats_paragraph_colour(self):
        css = (BF / 'pass.css').read_text()
        self.assertIn('.ps .ps-main p.eyebrow{color:var(--p-gold-text)}', css)

    def test_mini_player_clears_safe_area_and_is_tappable(self):
        css = (BF / 'player.css').read_text()
        self.assertIn('env(safe-area-inset-bottom)', css)
        self.assertNotIn('.pl-rnd{width:36px;height:36px', css)
        self.assertIn('body:has(.player-mini)', css)
