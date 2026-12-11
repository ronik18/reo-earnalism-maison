"""Store apps are reader apps: the shell's user agent token closes every purchase path."""
import json
from django.test import TestCase

APP = {'HTTP_USER_AGENT': 'Mozilla/5.0 (Linux; Android 14) AppleWebKit/537.36 EarnalismApp/1.0'}
BROWSER = {'HTTP_USER_AGENT': 'Mozilla/5.0 (Linux; Android 14) Chrome/130 Mobile Safari/537.36'}


class InAppPurchaseGateTests(TestCase):
    def test_in_app_pass_page_has_no_price_or_purchase_link(self):
        response = self.client.get('/en/pass/', **APP)
        html = response.content.decode()
        self.assertEqual(response.status_code, 200)
        self.assertIn('Membership is managed on the web', html)
        for forbidden in ('₹', 'commerce-island', 'commerce-bootstrap', 'checkout.razorpay.com', 'cdn.paddle.com', 'href="/en/checkout/'):
            self.assertNotIn(forbidden, html)

    def test_browser_pass_page_is_unchanged(self):
        html = self.client.get('/en/pass/', **BROWSER).content.decode()
        self.assertNotIn('Membership is managed on the web', html)

    def test_in_app_navigation_hides_pass_links_but_browser_keeps_them(self):
        app = self.client.get('/en/', **APP).content.decode()
        web = self.client.get('/en/', **BROWSER).content.decode()
        self.assertNotIn('/en/pass/', app)
        self.assertIn('/en/pass/', web)

    def test_in_app_cannot_create_orders_subscriptions_or_mandates(self):
        for path in ('/api/v1/commerce/orders', '/api/v1/commerce/subscriptions', '/api/v1/commerce/mandates'):
            response = self.client.post(path, data=json.dumps({}), content_type='application/json', **APP)
            self.assertEqual(response.status_code, 403, path)
            self.assertEqual(response.json()['code'], 'in_app_unavailable')

    def test_browser_requests_are_not_blocked_by_the_gate(self):
        response = self.client.post('/api/v1/commerce/orders', data=json.dumps({}), content_type='application/json', **BROWSER)
        self.assertNotEqual(response.json().get('code'), 'in_app_unavailable')

    def test_in_app_google_sign_in_is_closed(self):
        self.assertEqual(self.client.get('/api/v1/auth/google', **APP).status_code, 403)
