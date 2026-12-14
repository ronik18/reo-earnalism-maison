from django.test import TestCase, override_settings


@override_settings(FREE_ACCESS_ENABLED=False)
class RefundPolicyPageTests(TestCase):
    def test_refund_page_lists_prices_from_offer_specs_and_both_sellers(self):
        response = self.client.get('/en/refunds/', HTTP_HOST='testserver')
        self.assertEqual(response.status_code, 200)
        body = response.content.decode()
        for text in ('Refund and cancellation policy', 'Paddle.com is the merchant of record', 'within 14 days', 'Razorpay',
                     'INR 99 for one month', 'INR 999 for one year', 'USD 3.99 per month', 'USD 39 per year', 'GBP 3.49 per month', 'GBP 34 per year'):
            self.assertIn(text, body)

    def test_footer_links_refund_policy(self):
        body = self.client.get('/en/terms/', HTTP_HOST='testserver').content.decode()
        self.assertIn('href="/en/refunds/"', body)

    def test_unknown_locale_is_404(self):
        self.assertEqual(self.client.get('/xx/refunds/', HTTP_HOST='testserver').status_code, 404)

