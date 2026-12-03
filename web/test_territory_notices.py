"""Every active territory has its own privacy section; availability names the active countries."""
from django.core.exceptions import ImproperlyConfigured
from django.test import TestCase, override_settings
from config.territories import validate_territory_notices

ROWS = {'IN': {'name': 'India', 'version': 'IN-test-v1', 'sections': [{'heading': 'India', 'body': 'Indian rights text.'}]},
        'SG': {'name': 'Singapore', 'version': 'SG-test-v1', 'sections': [{'heading': 'Singapore (PDPA)', 'body': 'Data Protection Officer: sales@reoenterprise.org.'}]}}


class TerritoryNoticeConfigTests(TestCase):
    def test_active_territory_without_notice_fails_startup(self):
        with self.assertRaises(ImproperlyConfigured):
            validate_territory_notices({'IN': ROWS['IN']}, ('IN', 'SG'))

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
        # 29 Nov 2026: IN and US rows changed for adult-only accounts (v3); GB gains the visit-counting section (v3, 3 Dec 2026).
        self.assertEqual({c: versions[c] for c in ('US', 'IN')}, {c: f'{c}-notice-2026-11-29-v3' for c in ('US', 'IN')})
        self.assertEqual(versions['GB'], 'GB-notice-2026-12-03-v3')
        self.assertTrue(all(versions[c] == f'{c}-notice-2026-11-28-v1' for c in ('SG', 'PH', 'TH')))
        self.assertEqual(set(versions), {'IN', 'US', 'GB', 'SG', 'PH', 'TH'})

    def test_us_and_gb_privacy_names_paddle_as_merchant_of_record(self):
        rows = self.shipped()
        for code in ('US', 'GB'):
            body = ' '.join(s['body'] for s in rows[code]['sections'])
            for phrase in ('Paddle.com Market Limited', 'merchant of record', 'your email address, country (and postal code where required) and payment details',
                           'Paddle’s privacy notice at paddle.com/legal/privacy explains how Paddle uses this information', 'order and transaction references'):
                self.assertIn(phrase, body, code)
            for overstated in ('your name', 'billing address', 'independent controller'):
                self.assertNotIn(overstated, body, code)
        self.assertNotIn('Paddle', ' '.join(s['body'] for c in ('IN', 'SG', 'PH', 'TH') for s in rows[c]['sections']))

    def test_in_privacy_names_razorpay_for_purchases(self):
        body = ' '.join(s['body'] for s in self.shipped()['IN']['sections'])
        self.assertIn('Razorpay Software Private Limited', body)
        self.assertIn('processes the payment for us', body)
        self.assertIn('razorpay.com/privacy', body)

    def test_privacy_version_bumped(self):
        from accounts.models import Consent
        from accounts.services import register_member
        register_member('notice-v2@example.test', 'Notice-Version-Strong-47', account_capacity='adult', account_notice_version='india-account-v1', account_terms_consent=True)
        self.assertEqual(Consent.objects.get(user__email='notice-v2@example.test').necessary_notice_version, 'earnalism-privacy-2026-11-29-adult-v1')

    def test_shipped_notices_cover_all_launch_territories(self):
        import json
        from django.conf import settings
        rows = json.loads((settings.BASE_DIR / 'contracts/territory-notices.json').read_text())
        launch = ('IN', 'US', 'GB', 'SG', 'PH', 'TH')
        self.assertEqual(validate_territory_notices(rows, launch).keys() >= set(launch), True)


@override_settings(INDIA_FIRST_LAUNCH_ENABLED=True, MAISON_SERVICE_TERRITORIES=('IN', 'SG'), TERRITORY_NOTICES=ROWS)
class TerritoryNoticePageTests(TestCase):
    def test_privacy_page_renders_each_active_territory_section(self):
        response = self.client.get('/en/privacy/')
        self.assertContains(response, 'Singapore (PDPA)')
        self.assertContains(response, 'Data Protection Officer')
        self.assertContains(response, 'Indian rights text.')

    def test_providers_section_names_paddle_and_razorpay_only_for_purchases(self):
        response = self.client.get('/en/privacy/')
        self.assertContains(response, 'Only for Pass purchases: Paddle.com sells the Pass as merchant of record in the United States and the United Kingdom, and Razorpay processes Pass payments in India')

    def test_paid_plan_terms_only_when_free_access_is_off(self):
        free_lines = ('not part of this free service', 'free-service terms', 'do not commit you to a future paid offer', 'Free access · Updated',
                      'provides free account and reading services', 'New paid purchases are disabled during free access',
                      'বিনামূল্যে প্রবেশাধিকার চলাকালীন নতুন অর্থপ্রদত্ত কেনাকাটা বন্ধ')
        for locale in ('en', 'bn'):
            with self.subTest(locale=locale), override_settings(FREE_ACCESS_ENABLED=True):
                response = self.client.get(f'/{locale}/terms/', follow=True)
                self.assertNotContains(response, 'Paid plans')
                self.assertNotContains(response, 'renews automatically')
                self.assertContains(response, 'not part of this free service')
                self.assertContains(response, 'Free access · Updated 29 November 2026')
            with self.subTest(locale=locale), override_settings(FREE_ACCESS_ENABLED=False):
                response = self.client.get(f'/{locale}/terms/', follow=True)
                self.assertContains(response, 'Paid plans')
                self.assertContains(response, 'renews automatically at the price shown when you bought it until you cancel')
                self.assertContains(response, 'Paddle’s buyer terms')
                self.assertContains(response, 'it does not renew automatically')
                self.assertContains(response, 'Updated 29 November 2026')
                for line in free_lines:
                    self.assertNotContains(response, line)

    @override_settings(INDIA_FIRST_LAUNCH_ENABLED=False)
    def test_base_terms_drop_free_access_lines_in_paid_mode(self):
        with override_settings(FREE_ACCESS_ENABLED=False):
            response = self.client.get('/en/terms/')
            self.assertContains(response, 'Paid plans')
            self.assertNotContains(response, 'New paid purchases are disabled during free access')
            self.assertNotContains(response, 'any future commercial offer')

    def test_terms_name_the_active_countries(self):
        response = self.client.get('/en/terms/')
        self.assertContains(response, 'India and Singapore')
        self.assertNotContains(response, 'currently available from India')


@override_settings(INDIA_FIRST_LAUNCH_ENABLED=True, GUARDIAN_AUTHORIZATION_ENABLED=True, MAISON_SERVICE_TERRITORIES=('IN',), TERRITORY_NOTICES=ROWS)
class GuardianDisclosureTests(TestCase):
    def test_privacy_never_describes_a_parent_route(self):
        # Owner instruction, 29 Nov 2026: the parent route is retired even if the flag is set.
        response = self.client.get('/en/privacy/')
        self.assertNotContains(response, 'Parents and younger readers in India')
        self.assertContains(response, 'do not knowingly collect personal information from children')
        self.assertContains(response, 'a parent or legal guardian can write to sales@reoenterprise.org')

    @override_settings(GUARDIAN_AUTHORIZATION_ENABLED=False)
    def test_parent_route_disclosure_only_when_route_is_live(self):
        self.assertNotContains(self.client.get('/en/privacy/'), 'Parents and younger readers in India')
