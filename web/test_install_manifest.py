"""Installable web app: the manifest and the footer install control (pipeline plan Task 7).

The button only appears client-side after the browser offers an install (beforeinstallprompt), so the server renders it hidden.
"""
import json
import re
from pathlib import Path

from django.conf import settings
from django.test import SimpleTestCase, TestCase

ICONS = Path(settings.BASE_DIR) / 'static/maison/icons'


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
            self.assertEqual(icon.get('purpose', 'any'), 'any', 'no maskable entry without a maskable file')
            self.assertTrue((ICONS / icon['src']).is_file(), icon['src'])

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

    def test_manifest_link_still_points_at_the_webmanifest(self):
        self.assertRegex(self.get(), r'<link rel="manifest" href="[^"]*maison/icons/site\.webmanifest">')
