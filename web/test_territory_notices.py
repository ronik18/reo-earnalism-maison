"""Every active territory has its own privacy section; availability names the active countries."""
from django.core.exceptions import ImproperlyConfigured
from django.test import TestCase, override_settings
from config.territories import validate_territory_notices

ROWS = {'IN': {'name': 'India', 'sections': [{'heading': 'India', 'body': 'Indian rights text.'}]},
        'SG': {'name': 'Singapore', 'sections': [{'heading': 'Singapore (PDPA)', 'body': 'Data Protection Officer: sales@reoenterprise.org.'}]}}


class TerritoryNoticeConfigTests(TestCase):
    def test_active_territory_without_notice_fails_startup(self):
        with self.assertRaises(ImproperlyConfigured):
            validate_territory_notices({'IN': ROWS['IN']}, ('IN', 'SG'))

    def test_notice_row_needs_sections(self):
        with self.assertRaises(ImproperlyConfigured):
            validate_territory_notices({'IN': {'name': 'India', 'sections': []}}, ('IN',))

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
