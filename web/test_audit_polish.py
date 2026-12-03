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


class LibraryHomePolishTests(SimpleTestCase):
    def css(self, name):
        return (BF / name).read_text()

    def test_selects_keep_their_chevron_and_the_count_row_wraps(self):
        css = self.css('library.css')
        self.assertIn('background-color:var(--bf-paper', css)
        self.assertIn('.lib select{padding-right:42px}', css)
        self.assertIn('.lib-count .lib-acts{margin:0;flex-wrap:wrap', css)
        self.assertNotIn('flex-wrap:nowrap', css)

    def test_empty_state_and_more_filters_do_not_inherit_legacy_box(self):
        css = self.css('library.css')
        self.assertIn('.lib-empty::before{display:none}', css)
        self.assertIn('.lib-more{margin-top:16px;border:0', css)

    def test_menu_button_and_home_hero_spacing(self):
        self.assertIn('.bf-head .bf-menu-btn{font:600 .9375rem', self.css('bf.css'))
        self.assertIn('.bfh .bfh-eyebrow,.bfh .bfh-lede,.bfh .bfh-k{margin-bottom:0}', self.css('home.css'))

    def test_home_ways_open_the_matching_shelf_and_explore_clears_to_explore(self):
        root = Path(settings.BASE_DIR) / 'templates/web'
        home = (root / 'home.html').read_text()
        self.assertIn("?format=reader\">Open a classic", home)
        self.assertIn("?format=audio\">Enter the listening room", home)
        self.assertIn("url_name == 'explore'", (root / 'search.html').read_text())


from django.test import TestCase, override_settings


@override_settings(LOCAL=True, MAISON_LOCAL_FIXTURES=True, FREE_ACCESS_ENABLED=True)
class SignupReturnTests(TestCase):
    def test_pass_page_signup_returns_to_the_pass_page(self):
        html = self.client.get('/en/pass/').content.decode()
        self.assertIn('/en/sign-up/?return_to=/en/pass/', html)

    def test_explore_signup_still_returns_to_explore(self):
        html = self.client.get('/en/explore/').content.decode()
        self.assertIn('/en/sign-up/?return_to=/en/explore/', html)

    def test_unavailable_houses_are_labelled_not_linked(self):
        html = self.client.get('/en/explore/').content.decode()
        self.assertIn('lib-houses', html)
        self.assertNotIn('?house=interview', html)
        self.assertIn('lib-house-soon', html)


@override_settings(LOCAL=True, MAISON_LOCAL_FIXTURES=True, FREE_ACCESS_ENABLED=True)
class ShortSearchHintTests(TestCase):
    def test_two_letter_search_says_why_nothing_matched(self):
        html = self.client.get('/en/search/?q=zq').content.decode()
        self.assertIn('Try at least three letters', html)
