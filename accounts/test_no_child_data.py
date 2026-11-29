"""Owner instruction, 29 Nov 2026: "Do not collect any child's data anywhere."

Every territory is adult-only, every account needs the 18+ declaration and the
guardian/parent child-account route refuses for every caller in every territory.
"""
import uuid
from django.conf import settings
from django.test import TestCase, override_settings
from core.api import DomainError
from core.models import AuditEvent, OperationReceipt
from . import enrollment, guardian, services
from .models import User, GuardianAuthorization

NOTICE = {'account_notice_version': 'india-account-v1', 'account_terms_consent': True}
ADULT = {'account_capacity': 'adult', **NOTICE}
PASSWORD = {'password_purpose_consent': True, 'password_purpose_version': 'password-account-v1'}
WEB_PASSWORD = {'password_purpose_consent': 'on', 'password_purpose_version': 'password-account-v1'}
PASS = 'Original-Adult-Only-Passphrase-47'
GUARDIAN_PATHS = [
    'me/guardian/policies', 'me/guardian/authorizations', 'me/guardian/authorizations/{a}',
    'me/guardian/authorizations/{a}/withdraw', 'me/guardian/authorizations/{a}/claim-capability',
    'me/guardian/authorizations/{a}/claim', 'staff/guardian/authorizations/{a}/review',
    'me/guardian/authorizations/{a}/privacy-requests', 'me/guardian/authorizations/{a}/privacy-requests/{p}',
    'me/guardian/authorizations/{a}/privacy-requests/{p}/download', 'me/guardian/authorizations/{a}/privacy-requests/{p}/file',
]
# A re-enabled flag or a stale policy must not reopen the route.
STALE = {'IN:account_processing:india-parent-v1:india-parent-electronic-v1': {
    'enabled': True, 'public_enabled': True, 'lifetime': 'until_withdrawn', 'record_retention_seconds': 604800,
    'legal_review_ref': 'stale', 'collection_route_ref': 'stale'}}


def register(email, territory, **declaration):
    from .password_consent import validate_password_purpose_consent
    return services.register_member(email, PASS, display_name='Reader', territory=territory,
                                    password_consent=validate_password_purpose_consent(dict(PASSWORD)), **declaration)


class AdultOnlyConfigurationTests(TestCase):
    def test_every_service_territory_is_adult_only_and_guardian_is_off(self):
        for code in settings.MAISON_SERVICE_TERRITORIES:
            self.assertEqual(settings.MAISON_ACCOUNT_MODES[code], 'adult_only')
        self.assertEqual(set(settings.MAISON_ACCOUNT_MODES.values()), {'adult_only'})
        self.assertIs(settings.GUARDIAN_AUTHORIZATION_ENABLED, False)
        self.assertEqual(settings.GUARDIAN_AUTHORIZATION_POLICIES, {})

    def test_open_mode_is_no_longer_accepted_at_startup(self):
        from django.core.exceptions import ImproperlyConfigured
        from config.territories import validate_account_modes
        with self.assertRaises(ImproperlyConfigured):
            validate_account_modes({'IN': 'open'}, ('IN',))

    @override_settings(MAISON_ACCOUNT_MODES={'IN': 'open'})
    def test_a_stale_open_setting_still_resolves_adult_only(self):
        self.assertEqual(enrollment.account_mode('IN'), 'adult_only')


class AdultDeclarationSignupTests(TestCase):
    def test_india_signup_without_adult_declaration_is_refused(self):
        for flags in ({'INDIA_FIRST_LAUNCH_ENABLED': True}, {'INDIA_FIRST_LAUNCH_ENABLED': False}):
            with self.subTest(**flags), self.settings(**flags):
                with self.assertRaises(DomainError) as error:
                    register('in-no-declaration@example.test', 'IN', **NOTICE)
                self.assertEqual((error.exception.code, error.exception.status), ('adult_declaration_required', 422))
                with self.assertRaises(DomainError) as error:
                    register('in-no-declaration@example.test', 'IN')
                self.assertEqual(error.exception.code, 'account_permission_required')
        self.assertFalse(User.objects.filter(email='in-no-declaration@example.test').exists())

    def test_india_api_signup_without_adult_declaration_is_refused(self):
        body = {'email': 'in-api@example.test', 'password': PASS, 'display_name': 'Reader', **PASSWORD, **NOTICE}
        response = self.client.post('/api/v1/auth/register', body, content_type='application/json')
        self.assertEqual(response.status_code, 422)
        self.assertEqual(response.json()['code'], 'adult_declaration_required')
        self.assertFalse(User.objects.filter(email='in-api@example.test').exists())

    def test_india_web_signup_without_adult_declaration_is_refused(self):
        response = self.client.post('/en/sign-up/', {'email': 'in-web@example.test', 'password': PASS,
            'account_notice_version': 'india-account-v1', 'account_terms_consent': 'on', **WEB_PASSWORD})
        self.assertEqual(response.status_code, 422)
        self.assertNotContains(response, 'in-web@example.test', status_code=422)
        self.assertFalse(User.objects.filter(email='in-web@example.test').exists())

    def test_india_signup_with_adult_declaration_creates_an_adult_account(self):
        register('in-adult@example.test', 'IN', **ADULT)
        user = User.objects.get(email='in-adult@example.test')
        self.assertFalse(user.guardian_managed)
        event = AuditEvent.objects.get(actor=user, action='account.capacity_declared')
        self.assertEqual(event.detail['account_capacity'], 'adult')

    def test_signup_page_always_asks_for_the_adult_declaration(self):
        for flags in ({'INDIA_FIRST_LAUNCH_ENABLED': True}, {'INDIA_FIRST_LAUNCH_ENABLED': False}):
            with self.subTest(**flags), self.settings(**flags):
                page = self.client.get('/en/sign-up/').content.decode()
                self.assertIn('name="account_capacity" value="adult"', page)
                self.assertIn('I am 18 or older', page)
                self.assertIn('do not knowingly collect children', page)
                self.assertNotIn('Help a younger reader', page)
                self.assertNotIn('/guardian/', page)

    def test_internal_guardian_account_creation_is_refused(self):
        with self.assertRaises(DomainError) as error:
            services.register_member('child@example.test', PASS, _guardian_account=True, _return_created_user=True, **ADULT)
        self.assertEqual(error.exception.code, 'child_accounts_unavailable')
        self.assertFalse(User.objects.filter(email='child@example.test').exists())


class GuardianRouteRefusedTests(TestCase):
    def assert_refused(self, response):
        self.assertEqual(response.status_code, 410, response.content)
        self.assertEqual(response.json()['code'], 'child_accounts_unavailable')
        self.assertIn('adults 18 or older', response.json()['detail'])

    def test_guardian_routes_refuse_in_every_territory_even_when_reenabled(self):
        parent = User.objects.create_user('parent@example.test', PASS, is_verified=True)
        ids = {'a': uuid.uuid4(), 'p': uuid.uuid4()}
        territories = sorted(set(settings.MAISON_SERVICE_TERRITORIES) | set(settings.MAISON_ACCOUNT_MODES))
        with self.settings(GUARDIAN_AUTHORIZATION_ENABLED=True, GUARDIAN_AUTHORIZATION_POLICIES=STALE, INDIA_FIRST_LAUNCH_ENABLED=True):
            for territory in territories:
                for signed_in in (False, True):
                    if signed_in:self.client.force_login(parent)
                    else:self.client.logout()
                    for template in GUARDIAN_PATHS:
                        path = '/api/v1/' + template.format(**ids)
                        for method in ('get', 'post'):
                            with self.subTest(territory=territory, signed_in=signed_in, path=path, method=method):
                                kwargs = {'content_type': 'application/json'} if method == 'post' else {}
                                data = {'jurisdiction': territory, 'purpose': 'account_processing', 'notice_version': 'india-parent-v1',
                                        'method': 'india-parent-electronic-v1', 'parent_declared_adult': True, 'guardian_permission': True, **NOTICE} if method == 'post' else None
                                self.assert_refused(getattr(self.client, method)(path, data, HTTP_CF_IPCOUNTRY=territory, **kwargs))
        self.assertFalse(GuardianAuthorization.objects.exists())
        self.assertFalse(OperationReceipt.objects.filter(kind__startswith='guardian.').exists())
        self.assertFalse(User.objects.filter(guardian_managed=True).exists())

    def test_guardian_views_refuse_when_called_directly_in_every_territory(self):
        import json
        from django.test import RequestFactory
        from . import guardian_views
        parent = User.objects.create_user('direct-parent@example.test', PASS, is_verified=True)
        views = [(guardian_views.unavailable, {}), (guardian_views.policies, {}), (guardian_views.authorizations, {}),
                 (guardian_views.detail, {'authorization_id': str(uuid.uuid4())}),
                 (guardian_views.withdraw, {'authorization_id': str(uuid.uuid4())}),
                 (guardian_views.claim_capability, {'authorization_id': str(uuid.uuid4())}),
                 (guardian_views.claim, {'authorization_id': str(uuid.uuid4())}),
                 (guardian_views.privacy_requests, {'authorization_id': str(uuid.uuid4())})]
        body = json.dumps({'jurisdiction': 'IN', 'purpose': 'account_processing', 'notice_version': 'india-parent-v1',
                           'method': 'india-parent-electronic-v1', 'parent_declared_adult': True, 'guardian_permission': True, **NOTICE})
        territories = sorted(set(settings.MAISON_PUBLICATION_TERRITORIES) | set(settings.MAISON_ACCOUNT_MODES))
        with self.settings(GUARDIAN_AUTHORIZATION_ENABLED=True, GUARDIAN_AUTHORIZATION_POLICIES=STALE, INDIA_FIRST_LAUNCH_ENABLED=True):
            for territory in territories:
                for view, kwargs in views:
                    for method in ('get', 'post'):
                        request = getattr(RequestFactory(), method)('/api/v1/me/guardian/authorizations', **({'data': body, 'content_type': 'application/json'} if method == 'post' else {}))
                        request.user = parent; request.territory = territory; request.request_id = str(uuid.uuid4())
                        response = view(request, **kwargs)
                        if response.status_code == 405:continue  # the original view does not take this method
                        with self.subTest(territory=territory, view=view.__name__, method=method):
                            self.assertEqual(response.status_code, 410, response.content)
                            self.assertEqual(json.loads(response.content)['code'], 'child_accounts_unavailable')
        self.assertFalse(GuardianAuthorization.objects.exists())

    def test_guardian_service_functions_refuse_when_called_directly(self):
        with self.settings(GUARDIAN_AUTHORIZATION_ENABLED=True, GUARDIAN_AUTHORIZATION_POLICIES=STALE):
            for call in (guardian.enabled, guardian.policies,
                         lambda: guardian._policy('IN', 'account_processing', 'india-parent-v1', 'india-parent-electronic-v1'),
                         lambda: enrollment.parent_declaration({'parent_declared_adult': True, 'guardian_permission': True, **NOTICE})):
                with self.subTest(call=call):
                    with self.assertRaises(DomainError) as error:
                        call()
                    self.assertEqual((error.exception.code, error.exception.status), ('child_accounts_unavailable', 410))

    def test_guardian_web_page_is_retired(self):
        with self.settings(GUARDIAN_AUTHORIZATION_ENABLED=True):
            self.assertEqual(self.client.get('/en/guardian/').status_code, 404)

    def test_existing_guardian_rows_are_kept_and_grant_no_access(self):
        from datetime import timedelta
        from django.utils import timezone
        parent = User.objects.create_user('kept-parent@example.test', PASS, is_verified=True)
        child = User.objects.create_user('kept-child@example.test', PASS, is_verified=True, guardian_managed=True)
        row = GuardianAuthorization.objects.create(guardian=parent, child=child, jurisdiction='IN', purpose='account_processing',
            notice_version='india-parent-v1', method='india-parent-electronic-v1', policy_sha256='0' * 64,
            status='authorized', reviewed_at=timezone.now(), evidence_sha256='1' * 64, expires_at=timezone.now() + timedelta(days=1))
        with self.settings(GUARDIAN_AUTHORIZATION_ENABLED=True, GUARDIAN_AUTHORIZATION_POLICIES=STALE):
            self.assertFalse(guardian.account_available(child))
        self.assertFalse(guardian.account_available(child))
        self.assertTrue(GuardianAuthorization.objects.filter(pk=row.pk).exists())
        self.assertTrue(User.objects.filter(pk=child.pk).exists())
