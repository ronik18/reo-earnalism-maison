"""Header Read/Listen/Watch links carry their own icons, and the Pass guest card keeps its inner margin."""
import re
from pathlib import Path

from django.conf import settings
from django.test import SimpleTestCase, TestCase, override_settings

BF = Path(settings.BASE_DIR) / 'static/maison/bf'


@override_settings(LOCAL=True, MAISON_LOCAL_FIXTURES=True, FREE_ACCESS_ENABLED=True)
class NavIconTests(TestCase):
    def test_each_stage_link_names_its_own_icon(self):
        html = self.client.get('/en/pass/').content.decode()
        for name in ('read', 'listen', 'watch'):
            self.assertEqual(len(re.findall(r'<a [^>]*data-m="%s"' % name, html)), 1, name)
        self.assertNotRegex(html, r'data-m[ >]')

    def test_each_icon_is_defined_and_the_old_ribbon_is_gone(self):
        css = (BF / 'bf.css').read_text()
        for name in ('read', 'listen', 'watch'):
            self.assertRegex(css, r'\.bf-nav a\[data-m=%s\]\{--ic:url\("data:image/svg\+xml' % name)
        self.assertNotIn('clip-path:polygon(0 0,100% 0,100% 100%,50% 72%', css)
        self.assertIn('mask:var(--ic)', css.replace('-webkit-mask', ''))


class PassCardMarginTests(SimpleTestCase):
    def test_the_light_empty_state_card_has_padding(self):
        css = (BF / 'pass.css').read_text()
        self.assertNotIn('.ps .empty-state{padding:0}', css)
        self.assertRegex(css, r'\.ps \.empty-state\{padding:[1-9]')
