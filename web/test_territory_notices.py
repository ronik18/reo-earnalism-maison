"""Every active territory has its own privacy section; availability names the active countries."""
from django.core.exceptions import ImproperlyConfigured
from django.test import TestCase, override_settings
from config.territories import validate_territory_notices

ROWS = {'IN': {'name': 'India', 'version': 'IN-test-v1', 'sections': [{'heading': 'India', 'body': 'Indian rights text.'}]},
        'BR': {'name': 'Brazil', 'version': 'BR-test-v1', 'sections': [{'heading': 'Brazil (LGPD)', 'body': 'Encarregado contact: sales@reoenterprise.org.'}]}}


class TerritoryNoticeConfigTests(TestCase):
    def test_active_territory_without_notice_fails_startup(self):
        with self.assertRaises(ImproperlyConfigured):
            validate_territory_notices({'IN': ROWS['IN']}, ('IN', 'BR'))

    def test_notice_row_needs_sections(self):
        with self.assertRaises(ImproperlyConfigured):
            validate_territory_notices({'IN': {'name': 'India', 'sections': []}}, ('IN',))

    def test_row_without_version_refuses_startup(self):
        for version in (None, '', '  '):
            row = {**ROWS['IN'], 'version': version}
            with self.assertRaises(ImproperlyConfigured):
                validate_territory_notices({'IN': row}, ('IN',))

    def shipped(self):
        import json
        from django.conf import settings
        return json.loads((settings.BASE_DIR / 'contracts/territory-notices.json').read_text())

    def test_shipped_notice_versions(self):
        versions = {code: row['version'] for code, row in self.shipped().items()}
        self.assertEqual({c: versions[c] for c in ('US', 'GB', 'IN')}, {c: f'{c}-notice-2026-11-28-v2' for c in ('US', 'GB', 'IN')})
        self.assertTrue(all(versions[c] == f'{c}-notice-2026-11-28-v1' for c in ('BR', 'SG', 'MY', 'ID', 'PH', 'TH')))

    def test_us_and_gb_privacy_names_paddle_as_merchant_of_record(self):
        rows = self.shipped()
        for code in ('US', 'GB'):
            body = ' '.join(s['body'] for s in rows[code]['sections'])
            for phrase in ('Paddle.com Market Limited', 'merchant of record', 'name, email address, billing address or country and payment details',
                           'independent controller', 'paddle.com/legal/privacy', 'order and transaction references'):
                self.assertIn(phrase, body, code)
        self.assertNotIn('Paddle', ' '.join(s['body'] for c in ('IN', 'BR', 'SG') for s in rows[c]['sections']))

    def test_in_privacy_names_razorpay_for_purchases(self):
        body = ' '.join(s['body'] for s in self.shipped()['IN']['sections'])
        self.assertIn('Razorpay Software Private Limited', body)
        self.assertIn('processes the payment for us', body)
        self.assertIn('razorpay.com/privacy', body)

    def test_privacy_version_bumped(self):
        from accounts.models import Consent
        from accounts.services import register_member
        register_member('notice-v2@example.test', 'Notice-Version-Strong-47')
        self.assertEqual(Consent.objects.get(user__email='notice-v2@example.test').necessary_notice_version, 'earnalism-privacy-2026-11-28-v2')

    def test_shipped_notices_cover_all_launch_territories(self):
        import json
        from django.conf import settings
        rows = json.loads((settings.BASE_DIR / 'contracts/territory-notices.json').read_text())
        launch = ('IN', 'US', 'GB', 'BR', 'SG', 'MY', 'ID', 'PH', 'TH')
        self.assertEqual(validate_territory_notices(rows, launch).keys() >= set(launch), True)


@override_settings(INDIA_FIRST_LAUNCH_ENABLED=True, MAISON_SERVICE_TERRITORIES=('IN', 'BR'), TERRITORY_NOTICES=ROWS)
class TerritoryNoticePageTests(TestCase):
    def test_privacy_page_renders_each_active_territory_section(self):
        response = self.client.get('/en/privacy/')
        self.assertContains(response, 'Brazil (LGPD)')
        self.assertContains(response, 'Encarregado contact')
        self.assertContains(response, 'Indian rights text.')

    def test_providers_section_names_paddle_and_razorpay_only_for_purchases(self):
        response = self.client.get('/en/privacy/')
        self.assertContains(response, 'Only for Pass purchases: Paddle.com sells the Pass as merchant of record in the United States and the United Kingdom, and Razorpay processes Pass payments in India')

    def test_paid_plan_terms_only_when_free_access_is_off(self):
        with override_settings(FREE_ACCESS_ENABLED=True):
            self.assertNotContains(self.client.get('/en/terms/'), 'Paid plans')
        with override_settings(FREE_ACCESS_ENABLED=False):
            response = self.client.get('/en/terms/')
            self.assertContains(response, 'Paid plans')
            self.assertContains(response, 'renews automatically at the price shown when you bought it until you cancel')
            self.assertContains(response, 'Paddle’s buyer terms')
            self.assertContains(response, 'it does not renew automatically')

    def test_terms_name_the_active_countries(self):
        response = self.client.get('/en/terms/')
        self.assertContains(response, 'India and Brazil')
        self.assertNotContains(response, 'currently available from India')


@override_settings(INDIA_FIRST_LAUNCH_ENABLED=True, GUARDIAN_AUTHORIZATION_ENABLED=True, MAISON_SERVICE_TERRITORIES=('IN',), TERRITORY_NOTICES=ROWS)
class GuardianDisclosureTests(TestCase):
    def test_privacy_describes_the_live_parent_route(self):
        response = self.client.get('/en/privacy/')
        self.assertContains(response, 'Parents and younger readers in India')
        self.assertContains(response, 'specific current authority')
        self.assertContains(response, 'I’m 18 now')

    @override_settings(GUARDIAN_AUTHORIZATION_ENABLED=False)
    def test_parent_route_disclosure_only_when_route_is_live(self):
        self.assertNotContains(self.client.get('/en/privacy/'), 'Parents and younger readers in India')
