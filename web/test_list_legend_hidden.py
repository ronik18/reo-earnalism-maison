"""The personal list's group legend is for screen readers only.

Its class has to be defined in a stylesheet the page itself loads; otherwise the legend is drawn on the page.
"""
import re
import uuid
from pathlib import Path

from django.conf import settings
from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

STATIC = Path(settings.BASE_DIR) / 'static'
PASSWORD = 'Original-legend-password-47'


def rules(css):
    """Yield (selector, declarations) for every plain rule, including those inside an at-rule."""
    css = re.sub(r'/\*.*?\*/', '', css, flags=re.S)
    for match in re.finditer(r'([^{}]+)\{([^{}]*)\}', css):
        for selector in match.group(1).split(','):
            yield selector.strip(), re.sub(r'\s+', '', match.group(2))


class PersonalListLegendTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = get_user_model().objects.create_user(
            'list-legend@example.test', PASSWORD, is_verified=True)

    def page(self):
        # The real sign-in form: a member session here needs its device, which force_login does not create.
        sign_in = reverse('web:sign-in', args=['en'])
        self.client.get(sign_in)
        data = {'email': self.user.email, 'password': PASSWORD, 'return_to': '/en/vault/',
                'password_purpose_consent': 'on', 'password_purpose_version': 'password-account-v1'}
        if settings.CSRF_COOKIE_NAME in self.client.cookies:
            data['csrfmiddlewaretoken'] = self.client.cookies[settings.CSRF_COOKIE_NAME].value
        self.client.post(sign_in, data)
        response = self.client.get(reverse('web:personal-list', args=['en', uuid.uuid4()]))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'id="personal-list"')
        return response.content.decode()

    def loaded_css(self, html):
        sheets = {}
        for href in re.findall(r'<link rel="stylesheet" href="([^"?]+)', html):
            self.assertTrue(href.startswith(settings.STATIC_URL), href)
            sheets[href] = (STATIC / href[len(settings.STATIC_URL):]).read_text()
        return sheets

    def test_legend_class_is_defined_in_a_stylesheet_the_page_loads(self):
        html = self.page()
        legend = re.search(r'<fieldset id="list-controls"[^>]*><legend class="([^"]+)">([^<]+)</legend>', html)
        self.assertIsNotNone(legend, 'the list controls keep a named group')
        self.assertTrue(legend.group(2).strip(), 'the legend still carries the name a screen reader announces')
        sheets = self.loaded_css(html)
        self.assertIn(settings.STATIC_URL + 'maison/bf/library.css', sheets)
        for name in legend.group(1).split():
            # The class on its own: a rule scoped to an ancestor this page may not have does not count.
            found = [(href, declarations) for href, css in sheets.items()
                     for selector, declarations in rules(css) if selector == '.' + name]
            self.assertTrue(found, f'.{name} is on the legend but no stylesheet the page loads defines it')
            for href, declarations in found:
                # Clipped to one pixel, never display:none: hidden from the eye, still in the accessibility tree.
                for needed in ('position:absolute', 'width:1px', 'height:1px', 'overflow:hidden',
                               'clip-path:inset(50%)', 'white-space:nowrap'):
                    self.assertIn(needed, declarations, href)
                self.assertNotIn('display:none', declarations, href)
                self.assertNotIn('visibility:hidden', declarations, href)
