"""Installable web app: the manifest and the footer install control (pipeline plan Task 7).

The button only appears client-side after the browser offers an install (beforeinstallprompt), so the server renders it hidden.
"""
import json
import re
from pathlib import Path

from django.conf import settings
from django.test import SimpleTestCase, TestCase, override_settings

ICONS = Path(settings.BASE_DIR) / 'static/maison/icons'
PAPER = (251, 246, 236)  # #FBF6EC, the logo's own paper


class ManifestTests(SimpleTestCase):
    def manifest(self):
        return json.loads((ICONS / 'site.webmanifest').read_text())

    def test_manifest_is_standalone_and_has_192_and_512(self):
        manifest = self.manifest()
        self.assertEqual(manifest['display'], 'standalone')
        self.assertEqual((manifest['id'], manifest['scope']), ('/en/', '/'))
        self.assertEqual((manifest['name'], manifest['short_name']), ('Earnalism', 'Earnalism'))
        self.assertEqual((manifest['background_color'], manifest['theme_color']), ('#FBF6EC', '#FBF6EC'))
        sizes = {icon['sizes'] for icon in manifest['icons']}
        self.assertTrue({'192x192', '512x512'} <= sizes)
        for icon in manifest['icons']:
            self.assertEqual(icon['type'], 'image/png')
            self.assertIn(icon['purpose'], ('any', 'maskable'))
            self.assertTrue((ICONS / icon['src']).is_file(), icon['src'])

    def test_app_icons_are_the_emblem_and_name_set_not_the_tab_icons(self):
        """Owner's pick, 22 December 2026. The tab icons (icon-192, icon-512) stay the emblem alone."""
        entries = {(icon['src'], icon['sizes'], icon['purpose']) for icon in self.manifest()['icons']}
        self.assertEqual(entries, {('app-icon-192.png', '192x192', 'any'), ('app-icon-512.png', '512x512', 'any'),
                                   ('app-icon-maskable-512.png', '512x512', 'maskable')})

    def test_every_manifest_icon_is_an_opaque_png_of_its_declared_size_on_paper(self):
        from PIL import Image
        for icon in self.manifest()['icons']:
            with Image.open(ICONS / icon['src']) as image:
                size = tuple(int(n) for n in icon['sizes'].split('x'))
                self.assertEqual((image.format, image.size, image.mode), ('PNG', size, 'RGB'), icon['src'])
                for corner in ((0, 0), (size[0] - 1, 0), (0, size[1] - 1), (size[0] - 1, size[1] - 1)):
                    self.assertEqual(image.getpixel(corner), PAPER, icon['src'])

    def test_maskable_icon_keeps_its_artwork_inside_the_safe_zone(self):
        """A launcher may crop a maskable icon to the centred circle of 80% of its width; nothing may sit outside it."""
        from PIL import Image
        with Image.open(ICONS / 'app-icon-maskable-512.png') as image:
            size = image.size[0]
            centre, radius = (size - 1) / 2, 0.4 * size
            pixels = image.load()
            inked = 0
            for y in range(size):
                for x in range(size):
                    if max(abs(a - b) for a, b in zip(pixels[x, y], PAPER)) > 12:
                        inked += 1
                        self.assertLessEqual((x - centre) ** 2 + (y - centre) ** 2, radius ** 2, (x, y))
            self.assertGreater(inked, size * size // 20, 'the icon is not blank')

    def test_manifest_start_url_carries_attribution(self):
        manifest = self.manifest()
        self.assertEqual(manifest['start_url'], '/en/?utm_source=app&utm_medium=pwa')
        self.assertTrue(manifest['start_url'].startswith(manifest['id']))


class InstallControlTests(TestCase):
    def get(self, path='/en/'):
        response = self.client.get(path)
        self.assertEqual(response.status_code, 200, path)
        return response.content.decode()

    def test_footer_has_hidden_install_button_with_exact_copy(self):
        html = self.get()
        self.assertRegex(html, r'<button type="button" class="bf-btn bf-btn-gold" data-install-app hidden>Install the app</button>')
        self.assertLess(html.index('data-install-app'), html.index('class="bf-fine"'))

    def test_footer_has_hidden_ios_hint_with_exact_copy(self):
        html = self.get()
        self.assertRegex(html, r'<p class="bf-install-hint" data-install-ios hidden>On iPhone, tap Share, then Add to Home Screen\.</p>')

    def test_control_is_in_the_footer_only_and_has_no_inline_script_or_style(self):
        html = self.get()
        footer = html[html.index('<footer'):html.index('</footer>')]
        self.assertIn('data-install-app', footer)
        self.assertEqual(html.count('data-install-app'), 1)
        block = footer[footer.index('<div class="bf-install"'):footer.index('class="bf-fine"')]
        self.assertNotIn('style=', block)
        self.assertNotIn('onclick', block)

    def test_header_height_tokens_are_unchanged(self):
        css = (Path(settings.BASE_DIR) / 'static/maison/bf/bf.css').read_text()
        self.assertRegex(css, r'--bf-head-h:\s*76px|min-height:\s*76px|height:\s*76px')

    def test_the_manifest_comes_from_the_site_s_own_origin_when_static_files_do_not(self):
        """The security policy takes a manifest only from the site itself, and a start page has to share the manifest's
        origin. Linked from the asset host, the browser read neither and offered no install (23 December 2026)."""
        source = json.loads((ICONS / 'site.webmanifest').read_text())
        for design in ('bf', 'tt'):
            with self.subTest(design=design), override_settings(MAISON_DESIGN=design, STATIC_URL='https://assets.example/static/r1/'):
                self.assertIn('<link rel="manifest" href="/site.webmanifest">', self.get())
                response = self.client.get('/site.webmanifest')
                self.assertEqual((response.status_code, response['Content-Type']), (200, 'application/manifest+json'))
                served = json.loads(response.content)
                self.assertEqual([icon['src'] for icon in served['icons']],
                                 ['https://assets.example/static/r1/maison/icons/' + icon['src'] for icon in source['icons']])
                for icon in served['icons'] + source['icons']:
                    del icon['src']
                self.assertEqual(served, source)
                source = json.loads((ICONS / 'site.webmanifest').read_text())
