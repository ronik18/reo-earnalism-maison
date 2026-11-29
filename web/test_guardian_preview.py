"""The unqualified guardian preview must never become a collection journey."""
from html.parser import HTMLParser
from django.test import SimpleTestCase, override_settings


class InputElements(HTMLParser):
    def __init__(self):
        super().__init__()
        self.inputs = []

    def handle_starttag(self, tag, attrs):
        if tag in {'form', 'input', 'select', 'textarea'}:
            self.inputs.append(tag)


class GuardianPreviewTests(SimpleTestCase):
    @override_settings(GUARDIAN_AUTHORIZATION_ENABLED=False)
    def test_disabled_preview_is_not_publicly_available(self):
        for path in ('/en/guardian/', '/bn/guardian/'):
            self.assertEqual(self.client.get(path, follow=True).status_code, 404)

    @override_settings(GUARDIAN_AUTHORIZATION_ENABLED=True)
    def test_preview_stays_retired_even_when_the_flag_is_set(self):
        # Owner instruction, 29 Nov 2026: "Do not collect any child's data anywhere."
        for path in ('/en/guardian/', '/bn/guardian/'):
            self.assertEqual(self.client.get(path, follow=True).status_code, 404)

    @override_settings(GUARDIAN_AUTHORIZATION_ENABLED=True)
    def test_preview_rejects_submission_and_unknown_locale(self):
        response = self.client.post('/en/guardian/', {'child_email': 'not-collected@example.test'})
        self.assertEqual(response.status_code, 405)
        self.assertNotIn('not-collected@example.test', response.content.decode())
        self.assertEqual(self.client.get('/fr/guardian/').status_code, 404)
