"""Provider payment windows need their opener: COOP must allow popups (same-origin blanks Razorpay's bank window)."""
from django.conf import settings
from django.test import Client, TestCase


class OpenerPolicyTests(TestCase):
    def test_policy_allows_popups_we_open(self):
        self.assertEqual(settings.SECURE_CROSS_ORIGIN_OPENER_POLICY, 'same-origin-allow-popups')

    def test_header_is_sent(self):
        response = Client().get('/en/', secure=True)
        self.assertEqual(response['Cross-Origin-Opener-Policy'], 'same-origin-allow-popups')
