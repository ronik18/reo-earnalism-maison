"""Owner instruction, 29 Nov 2026: "Do not collect any child's data anywhere."

Every territory is adult-only, every account needs the 18+ declaration and the
guardian/parent child-account route refuses for every caller in every territory.
"""
import uuid
from django.conf import settings
from django.http import HttpRequest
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

    def sign_in(self, user):
        # force_login alone is signed out again by DeviceSessionMiddleware: the browser must hold the device cookie.
        self.client.force_login(user)
        request = HttpRequest()
        request.session = self.client.session
        services.bind_device(request, user)
        request.session.save()
        self.client.cookies[getattr(settings, 'DEVICE_COOKIE_NAME', '__Host-earnalism_device')] = request._maison_device_cookie

    def test_guardian_routes_refuse_in_every_territory_even_when_reenabled(self):
        parent = User.objects.create_user('parent@example.test', PASS, is_verified=True)
        ids = {'a': uuid.uuid4(), 'p': uuid.uuid4()}
        territories = sorted(set(settings.MAISON_SERVICE_TERRITORIES) | set(settings.MAISON_ACCOUNT_MODES))
        with self.settings(GUARDIAN_AUTHORIZATION_ENABLED=True, GUARDIAN_AUTHORIZATION_POLICIES=STALE, INDIA_FIRST_LAUNCH_ENABLED=True):
            for territory in territories:
                for signed_in in (False, True):
                    if signed_in:self.sign_in(parent)
                    else:self.client.logout()
                    for template in GUARDIAN_PATHS:
                        path = '/api/v1/' + template.format(**ids)
                        for method in ('get', 'post'):
                            with self.subTest(territory=territory, signed_in=signed_in, path=path, method=method):
                                kwargs = {'content_type': 'application/json'} if method == 'post' else {}
                                data = {'jurisdiction': territory, 'purpose': 'account_processing', 'notice_version': 'india-parent-v1',
                                        'method': 'india-parent-electronic-v1', 'parent_declared_adult': True, 'guardian_permission': True, **NOTICE} if method == 'post' else None
                                response = getattr(self.client, method)(path, data, HTTP_CF_IPCOUNTRY=territory, **kwargs)
                                # The signed-in half must really reach the route as the parent, not as a guest.
                                user = response.wsgi_request.user
                                self.assertEqual(user.pk if user.is_authenticated else None, parent.pk if signed_in else None)
                                self.assert_refused(response)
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


# ---- Fix round 1 (review of ecdc5d2) -------------------------------------
from datetime import timedelta
from io import StringIO
from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import Client
from django.utils import timezone
from core.models import OutboxJob
from .models import Device, EmailActionToken, RateLimitBucket
from .retention import cleanup_account_retention

DIRECT = {'jurisdiction': 'IN', 'purpose': 'account_processing', 'notice_version': 'india-parent-v1', 'method': 'india-parent-electronic-v1'}


def kept_household(child_email='kept-reader@example.test', guardian_email='kept-guardian@example.test', **row):
    """A parent/child pair as it may already exist from before 29 Nov 2026."""
    parent = User.objects.create_user(guardian_email, PASS, is_verified=True)
    child = User.objects.create_user(child_email, PASS, is_verified=True, guardian_managed=True, display_name='Kept reader')
    authorization = GuardianAuthorization.objects.create(guardian=parent, child=child, **{**DIRECT, 'policy_sha256': '0' * 64, 'status': 'authorized',
        'reviewed_at': timezone.now(), 'evidence_sha256': '1' * 64, 'expires_at': timezone.now().replace(year=9999), 'retain_until': None, **row})
    return parent, child, authorization


class ContactFormAdultDeclarationTests(TestCase):
    BODY = {'email': 'contact-writer@example.test', 'locale': 'en', 'category': 'account', 'message': 'Please help with my account.'}

    def test_contact_without_adult_declaration_is_refused_before_anything_is_stored(self):
        for extra in ({}, {'adult_confirmed': False}, {'adult_confirmed': 'true'}):
            with self.subTest(extra=extra):
                response = self.client.post('/api/v1/contact', {**self.BODY, **extra}, content_type='application/json')
                self.assertEqual(response.status_code, 422, response.content)
                self.assertEqual(response.json()['code'], 'adult_declaration_required')
        self.assertFalse(OutboxJob.objects.filter(kind='contact_support').exists())
        self.assertFalse(RateLimitBucket.objects.filter(purpose='contact').exists())

    def test_contact_with_adult_declaration_is_accepted(self):
        response = self.client.post('/api/v1/contact', {**self.BODY, 'adult_confirmed': True}, content_type='application/json')
        self.assertEqual(response.status_code, 202, response.content)
        self.assertEqual(OutboxJob.objects.filter(kind='contact_support').count(), 1)

    def test_contact_page_says_the_form_is_for_adults(self):
        with self.settings(SUPPORT_EMAIL='support@example.test'):
            page = self.client.get('/en/contact/').content.decode()
        self.assertIn('The contact form is for adults 18 or older', page)
        self.assertIn('a parent or legal guardian', page)


class OperatorDeleteAccountCommandTests(TestCase):
    """The address is read from a file or stdin, never argv; --apply must name the previewed account."""
    def write_file(self, value):
        import os, tempfile
        handle, path = tempfile.mkstemp(prefix='delete-account-test-')
        self.addCleanup(os.remove, path)
        with os.fdopen(handle, 'w') as file:
            file.write(value + '\n')
        return path

    def run_command(self, email, *args, stdin=None, requester='kept-guardian@example.test'):
        out = StringIO()
        if requester is not None and '--apply' in args:
            args = (*args, '--requester-email-file', self.write_file(requester))
        if stdin is not None:
            import sys
            from unittest.mock import patch
            with patch.object(sys, 'stdin', StringIO(stdin)):
                call_command('delete_account', '--email-file', '-', *args, stdout=out)
            return out.getvalue()
        call_command('delete_account', '--email-file', self.write_file(email), *args, stdout=out)
        return out.getvalue()

    def preview_id(self, email):
        import json
        return json.loads(self.run_command(email, '--reason', 'Parent request case 17'))['account']

    def test_preview_changes_nothing(self):
        _, child, row = kept_household()
        output = self.run_command(child.email, '--reason', 'Parent request case 17')
        self.assertIn('"dry_run": true', output)
        self.assertIn(str(child.public_id), output)
        child.refresh_from_db(); row.refresh_from_db()
        self.assertTrue(child.is_active); self.assertEqual(row.status, 'authorized')
        self.assertFalse(OutboxJob.objects.filter(kind='privacy_delete').exists())
        self.assertFalse(AuditEvent.objects.filter(action='privacy.operator_deletion').exists())

    def test_email_is_not_accepted_on_the_command_line(self):
        _, child, _ = kept_household()
        with self.assertRaises(CommandError):
            call_command('delete_account', '--email', child.email, '--reason', 'Parent request case 17', stdout=StringIO())

    def test_apply_requires_the_previewed_public_id(self):
        _, child, _ = kept_household()
        other = User.objects.create_user('other-kept@example.test', PASS, is_verified=True, guardian_managed=True)
        for extra, message in (([], 'confirm-id'), (['--confirm-id', str(other.public_id)], 'does not match'),
                               (['--confirm-id', 'not-a-uuid'], 'does not match')):
            with self.subTest(extra=extra), self.assertRaisesMessage(CommandError, message):
                self.run_command(child.email, '--reason', 'Parent request case 17', '--apply', *extra)
        child.refresh_from_db(); other.refresh_from_db()
        self.assertTrue(child.is_active); self.assertTrue(other.is_active)
        self.assertFalse(OutboxJob.objects.filter(kind='privacy_delete').exists())

    def test_apply_anonymises_a_kept_child_account_and_its_guardian_rows_with_an_audit_record(self):
        parent, child, row = kept_household()
        Device.objects.create(user=child, token_binding_sha256='2' * 64, expires_at=timezone.now() + timedelta(days=1))
        email = child.email
        account = self.preview_id(email)
        output = self.run_command(' KEPT-READER@example.test ', '--reason', 'Parent request case 17', '--apply', '--confirm-id', account)
        self.assertIn('"status": "anonymised"', output)
        child.refresh_from_db(); row.refresh_from_db()
        self.assertFalse(child.is_active); self.assertNotEqual(child.email, email); self.assertEqual(child.display_name, '')
        self.assertFalse(child.has_usable_password())
        self.assertFalse(Device.objects.filter(user=child, revoked_at=None).exists())
        self.assertEqual(row.status, 'withdrawn'); self.assertLessEqual(row.expires_at, timezone.now()); self.assertIsNotNone(row.retain_until)
        job = OutboxJob.objects.get(kind='privacy_delete', actor=child)
        self.assertEqual(job.status, 'done'); self.assertEqual(job.result['status'], 'anonymised')
        event = AuditEvent.objects.get(action='privacy.operator_deletion')
        self.assertEqual(event.detail['reason'], 'Parent request case 17')
        self.assertEqual(event.entity_id, str(job.pk))
        self.assertNotIn(email, str(event.detail))
        self.assertTrue(AuditEvent.objects.filter(action='privacy.account_anonymised', actor=child).exists())
        parent.refresh_from_db(); self.assertTrue(parent.is_active)
        # The withdrawn rows are then removed by routine retention once their proof window ends.
        GuardianAuthorization.objects.filter(pk=row.pk).update(retain_until=timezone.now() - timedelta(seconds=1))
        self.assertEqual(cleanup_account_retention(dry_run=False)['eligible']['guardian_authorizations'], 1)
        self.assertFalse(GuardianAuthorization.objects.filter(pk=row.pk).exists())

    def test_apply_requires_a_recorded_guardian_as_requester(self):
        _, child, _ = kept_household()
        account = self.preview_id(child.email)
        User.objects.create_user('someone-else@example.test', PASS, is_verified=True)
        for requester in (None, 'someone-else@example.test', child.email):
            with self.subTest(requester=requester), self.assertRaisesMessage(CommandError, 'recorded as this account'):
                self.run_command(child.email, '--reason', 'Parent request case 24', '--apply', '--confirm-id', account, requester=requester)
        child.refresh_from_db(); self.assertTrue(child.is_active)
        self.assertFalse(OutboxJob.objects.filter(kind='privacy_delete').exists())
        import json
        preview = json.loads(self.run_command(child.email, '--reason', 'Parent request case 24', '--requester-email-file', self.write_file('kept-guardian@example.test')))
        self.assertTrue(preview['requester_is_recorded_guardian'])

    def test_email_can_come_from_stdin(self):
        _, child, _ = kept_household()
        output = self.run_command(None, '--reason', 'Parent request case 20', stdin=child.email + '\n')
        self.assertIn(str(child.public_id), output)

    def test_adult_account_without_mailbox_proof_is_refused(self):
        # Review probe 5: a plain adult account was anonymised on a third-party claim.
        adult = User.objects.create_user('plain-adult@example.test', PASS, is_verified=True)
        with self.assertRaisesMessage(CommandError, 'Settings'):
            self.run_command(adult.email, '--reason', 'Claimed to be a parent', '--apply', '--confirm-id', str(adult.public_id))
        adult.refresh_from_db()
        self.assertTrue(adult.is_active); self.assertEqual(adult.email, 'plain-adult@example.test')
        self.assertFalse(OutboxJob.objects.filter(kind='privacy_delete').exists())
        self.assertFalse(AuditEvent.objects.filter(action='privacy.operator_deletion').exists())

    def test_retryable_failure_leaves_the_job_for_the_worker(self):
        from unittest.mock import patch
        from core.api import DomainError
        _, child, _ = kept_household()
        account = self.preview_id(child.email)
        with patch('accounts.privacy.delete_account', side_effect=DomainError('export_in_progress', 'The current export is finishing; deletion will retry.', 503)):
            with self.assertRaisesMessage(CommandError, 'retry'):
                self.run_command(child.email, '--reason', 'Parent request case 21', '--apply', '--confirm-id', account)
        job = OutboxJob.objects.get(kind='privacy_delete', actor=child)
        self.assertEqual(job.status, 'pending'); self.assertEqual(job.error_code, 'export_in_progress')
        with patch('accounts.privacy.delete_account', side_effect=DomainError('privacy_hold', 'Held.', 409)):
            with self.assertRaisesMessage(CommandError, 'privacy_hold'):
                self.run_command(child.email, '--reason', 'Parent request case 22', '--apply', '--confirm-id', account)
        self.assertEqual(OutboxJob.objects.filter(kind='privacy_delete', actor=child, status='blocked').count(), 1)

    def test_job_is_reclaimable_while_the_command_runs(self):
        from unittest.mock import patch
        _, child, _ = kept_household()
        account = self.preview_id(child.email)
        seen = {}
        def capture(job):
            current = OutboxJob.objects.get(pk=job.pk)
            seen['locked_until'] = current.locked_until
            return {'status': 'anonymised', 'retained_categories': []}
        with patch('accounts.privacy.delete_account', side_effect=capture):
            self.run_command(child.email, '--reason', 'Parent request case 23', '--apply', '--confirm-id', account)
        self.assertIsNotNone(seen['locked_until'])

    def test_target_is_verified(self):
        staff = User.objects.create_superuser('staff-target@example.test', PASS)
        for email, reason, message in (('nobody@example.test', 'Parent request case 18', 'No active member'),
                                       (staff.email, 'Parent request case 18', 'staff'),
                                       ('nobody@example.test', ' ', 'reason')):
            with self.subTest(email=email), self.assertRaisesMessage(CommandError, message):
                self.run_command(email, '--reason', reason, '--apply', '--confirm-id', str(uuid.uuid4()))
        self.assertFalse(OutboxJob.objects.filter(kind='privacy_delete').exists())
        _, child, _ = kept_household()
        account = self.preview_id(child.email)
        self.run_command(child.email, '--reason', 'Parent request case 19', '--apply', '--confirm-id', account)
        with self.assertRaisesMessage(CommandError, 'No active member'):
            self.run_command(child.email, '--reason', 'Parent request case 19', '--apply', '--confirm-id', account)


class KeptGuardianRowTests(TestCase):
    def test_already_queued_guardian_deletion_completes(self):
        from core.jobs import run_due_jobs
        parent, child, row = kept_household()
        rights = GuardianAuthorization.objects.create(guardian=parent, child=child, **{**DIRECT, 'purpose': 'privacy_delete', 'policy_sha256': '0' * 64,
            'status': 'authorized', 'reviewed_at': timezone.now(), 'evidence_sha256': '1' * 64, 'expires_at': timezone.now() + timedelta(days=1)})
        job = OutboxJob.objects.create(kind='privacy_delete', actor=child, dedupe_key='guardian-delete-queued', not_before=timezone.now(),
            payload={'guardian_authorization_id': str(rights.pk), 'guardian_requester_id': parent.pk})
        run_due_jobs()
        job.refresh_from_db(); child.refresh_from_db()
        self.assertEqual(job.status, 'done', job.error_code); self.assertEqual(job.result['status'], 'anonymised')
        self.assertFalse(child.is_active)

    def test_queued_guardian_deletion_for_someone_else_is_not_run(self):
        from core.jobs import run_due_jobs
        parent, child, row = kept_household()
        other = User.objects.create_user('unrelated@example.test', PASS, is_verified=True)
        job = OutboxJob.objects.create(kind='privacy_delete', actor=other, dedupe_key='guardian-delete-mismatch', not_before=timezone.now(),
            payload={'guardian_authorization_id': str(row.pk), 'guardian_requester_id': parent.pk})
        run_due_jobs()
        job.refresh_from_db(); other.refresh_from_db()
        self.assertNotEqual(job.status, 'done'); self.assertTrue(other.is_active)

    def test_queued_guardian_export_still_refuses(self):
        from core.jobs import run_due_jobs
        parent, child, row = kept_household()
        job = OutboxJob.objects.create(kind='privacy_export', actor=child, dedupe_key='guardian-export-queued', not_before=timezone.now(),
            payload={'guardian_authorization_id': str(row.pk), 'guardian_requester_id': parent.pk})
        run_due_jobs()
        job.refresh_from_db()
        self.assertNotEqual(job.status, 'done'); self.assertEqual(job.error_code, 'child_accounts_unavailable')

    def test_retention_retires_kept_rows_then_removes_them_after_the_proof_window(self):
        _, child, row = kept_household()
        Device.objects.create(user=child, token_binding_sha256='3' * 64, expires_at=timezone.now() + timedelta(days=1))
        preview = cleanup_account_retention()
        self.assertEqual(preview['eligible']['guardian_authorizations_retired'], 1)
        row.refresh_from_db(); self.assertEqual(row.status, 'authorized')
        result = cleanup_account_retention(dry_run=False)
        self.assertEqual(result['eligible']['guardian_authorizations_retired'], 1)
        row.refresh_from_db()
        self.assertEqual(row.status, 'withdrawn'); self.assertLessEqual(row.expires_at, timezone.now())
        self.assertGreater(row.retain_until, timezone.now())
        self.assertFalse(Device.objects.filter(user=child, revoked_at=None).exists())
        self.assertEqual(cleanup_account_retention(dry_run=False)['eligible']['guardian_authorizations_retired'], 0)
        self.assertTrue(GuardianAuthorization.objects.filter(pk=row.pk).exists())
        GuardianAuthorization.objects.filter(pk=row.pk).update(retain_until=timezone.now() - timedelta(seconds=1))
        self.assertEqual(cleanup_account_retention(dry_run=False)['eligible']['guardian_authorizations'], 1)
        self.assertFalse(GuardianAuthorization.objects.filter(pk=row.pk).exists())
        self.assertTrue(User.objects.filter(pk=child.pk).exists())

    def test_retention_keeps_held_rows(self):
        _, child, row = kept_household()
        AuditEvent.objects.create(action='legal.hold', entity_kind='GuardianAuthorization', entity_id=str(row.pk), detail={})
        GuardianAuthorization.objects.filter(pk=row.pk).update(status='withdrawn', expires_at=timezone.now() - timedelta(days=9), retain_until=timezone.now() - timedelta(days=1))
        cleanup_account_retention(dry_run=False)
        self.assertTrue(GuardianAuthorization.objects.filter(pk=row.pk).exists())

    def test_own_privacy_deletion_of_a_parent_withdraws_its_rows(self):
        from .privacy import delete_account
        parent, child, row = kept_household()
        job = OutboxJob.objects.create(kind='privacy_delete', actor=parent, dedupe_key='parent-own-delete', not_before=timezone.now(), payload={})
        self.assertEqual(delete_account(job)['status'], 'anonymised')
        row.refresh_from_db(); child.refresh_from_db()
        self.assertEqual(row.status, 'withdrawn'); self.assertIsNotNone(row.retain_until)
        self.assertTrue(child.is_active)

    def test_kept_child_gets_no_sign_in_reset_or_verification_mail(self):
        _, child, _ = kept_household()
        with self.settings(FEATURES={**settings.FEATURES, 'email_link': True}):
            services.request_magic_signin(child.email)
        services.request_password_reset(child.email)
        User.objects.filter(pk=child.pk).update(is_verified=False)
        services.request_email_verification(child.email)
        self.assertFalse(EmailActionToken.objects.filter(user=child).exists())
        self.assertFalse(OutboxJob.objects.filter(kind='email_action', actor=child).exists())
        # An ordinary adult account still gets its reset mail.
        adult = User.objects.create_user('adult-reset@example.test', PASS, is_verified=True)
        services.request_password_reset(adult.email)
        self.assertTrue(EmailActionToken.objects.filter(user=adult, purpose='password_reset').exists())


@override_settings(INDIA_FIRST_LAUNCH_ENABLED=False)
class IndependentAccountTests(TestCase):
    """The "I'm 18 now" route is an adult's own declaration and works in every territory."""
    def post(self, email, password, **extra):
        return self.client.post('/api/v1/auth/account-capacity', {'email': email, 'password': password, **PASSWORD, **ADULT, **extra}, content_type='application/json')

    def test_independence_keeps_the_same_account_and_ends_guardian_power(self):
        parent, child, row = kept_household()
        self.assertFalse(guardian.account_available(child))
        response = self.post(child.email, PASS)
        self.assertEqual(response.status_code, 202, response.content)
        child.refresh_from_db(); row.refresh_from_db()
        self.assertFalse(child.guardian_managed); self.assertTrue(child.is_active)
        self.assertEqual(row.status, 'withdrawn'); self.assertIsNotNone(row.retain_until)
        self.assertTrue(guardian.account_available(child))
        self.assertTrue(AuditEvent.objects.filter(actor=child, action='account.independent_capacity').exists())
        self.assertTrue(AuditEvent.objects.filter(actor=child, action='account.capacity_declared', detail__account_capacity='adult').exists())
        login = Client().post('/api/v1/auth/login', {'email': child.email, 'password': PASS, **PASSWORD}, content_type='application/json')
        self.assertEqual(login.status_code, 200, login.content)

    def test_independence_needs_the_adult_declaration(self):
        _, child, _ = kept_household()
        response = self.post(child.email, PASS, account_capacity='minor')
        self.assertEqual(response.status_code, 422)
        child.refresh_from_db(); self.assertTrue(child.guardian_managed)

    def test_wrong_or_unknown_credentials_are_uniform_and_change_nothing(self):
        _, child, row = kept_household()
        codes = [self.post(email, 'Wrong-Independent-Passphrase-1').json()['code'] for email in (child.email, 'unknown-reader@example.test')]
        self.assertEqual(codes, ['invalid_credentials', 'invalid_credentials'])
        child.refresh_from_db(); row.refresh_from_db()
        self.assertTrue(child.guardian_managed); self.assertEqual(row.status, 'authorized')

    def test_web_route_is_available_outside_india_first(self):
        self.assertEqual(self.client.get('/en/independent-account/').status_code, 200)
        self.assertContains(self.client.get('/en/sign-in/'), '/en/independent-account/')


class GuardianCsrfRefusalTests(TestCase):
    def test_anonymous_post_with_csrf_enforced_gets_410_not_403(self):
        client = Client(enforce_csrf_checks=True)
        for path in ('/api/v1/me/guardian/authorizations', f'/api/v1/me/guardian/authorizations/{uuid.uuid4()}/claim'):
            with self.subTest(path=path):
                response = client.post(path, {}, content_type='application/json')
                self.assertEqual(response.status_code, 410, response.content)
                self.assertEqual(response.json()['code'], 'child_accounts_unavailable')
        self.assertFalse(GuardianAuthorization.objects.exists())


class FixRound2GuardianDeletionTests(TestCase):
    """Review probe 1: a queued parent deletion must only delete a still guardian-managed, active account."""
    def queued_delete(self):
        parent, child, row = kept_household()
        rights = GuardianAuthorization.objects.create(guardian=parent, child=child, **{**DIRECT, 'purpose': 'privacy_delete', 'policy_sha256': '0' * 64,
            'status': 'authorized', 'reviewed_at': timezone.now(), 'evidence_sha256': '1' * 64, 'expires_at': timezone.now() + timedelta(days=1)})
        job = OutboxJob.objects.create(kind='privacy_delete', actor=child, dedupe_key=f'guardian-delete-{uuid.uuid4()}', not_before=timezone.now(),
            payload={'guardian_authorization_id': str(rights.pk), 'guardian_requester_id': parent.pk})
        return parent, child, rights, job

    def test_independence_cancels_the_queued_parent_deletion(self):
        from core.jobs import run_due_jobs
        _, child, rights, job = self.queued_delete()
        response = self.client.post('/api/v1/auth/account-capacity', {'email': child.email, 'password': PASS, **PASSWORD, **ADULT}, content_type='application/json')
        self.assertEqual(response.status_code, 202, response.content)
        job.refresh_from_db(); self.assertEqual(job.status, 'cancelled')
        run_due_jobs()
        child.refresh_from_db()
        self.assertTrue(child.is_active); self.assertEqual(child.email, 'kept-reader@example.test'); self.assertFalse(child.guardian_managed)

    def test_withdrawn_grant_or_independent_or_inactive_child_is_not_deleted(self):
        from core.jobs import run_due_jobs
        for change in ('withdrawn', 'independent', 'inactive'):
            with self.subTest(change=change):
                GuardianAuthorization.objects.all().delete(); OutboxJob.objects.all().delete(); User.objects.all().delete()
                _, child, rights, job = self.queued_delete()
                if change == 'withdrawn':GuardianAuthorization.objects.filter(pk=rights.pk).update(status='withdrawn', withdrawn_at=timezone.now())
                if change == 'independent':User.objects.filter(pk=child.pk).update(guardian_managed=False)
                if change == 'inactive':User.objects.filter(pk=child.pk).update(is_active=False)
                run_due_jobs()
                job.refresh_from_db(); child.refresh_from_db()
                self.assertNotEqual(job.status, 'done')
                self.assertEqual(child.email, 'kept-reader@example.test')

    def test_retention_does_not_withdraw_a_grant_with_a_queued_job(self):
        from core.jobs import run_due_jobs
        _, child, rights, job = self.queued_delete()
        cleanup_account_retention(dry_run=False)
        rights.refresh_from_db(); self.assertEqual(rights.status, 'authorized')
        run_due_jobs()
        job.refresh_from_db(); self.assertEqual(job.status, 'done', job.error_code)


class FixRound2RetentionTests(TestCase):
    def test_holds_block_the_retire_step(self):
        for hold in ('row', 'child', 'guardian'):
            with self.subTest(hold=hold):
                GuardianAuthorization.objects.all().delete(); AuditEvent.objects.all().delete(); User.objects.all().delete()
                parent, child, row = kept_household()
                target = {'row': ('GuardianAuthorization', row.pk), 'child': ('User', child.pk), 'guardian': ('User', parent.pk)}[hold]
                AuditEvent.objects.create(action='legal.hold', entity_kind=target[0], entity_id=str(target[1]), detail={})
                before = GuardianAuthorization.objects.filter(pk=row.pk).values('status', 'version', 'retain_until', 'expires_at').get()
                result = cleanup_account_retention(dry_run=False)
                self.assertEqual(result['eligible']['guardian_authorizations_retired'], 0)
                self.assertEqual(GuardianAuthorization.objects.filter(pk=row.pk).values('status', 'version', 'retain_until', 'expires_at').get(), before)

    def test_retire_never_shortens_a_later_deadline(self):
        # Review probe 4: a 200-day deadline became 6 days.
        later = timezone.now() + timedelta(days=200)
        _, _, row = kept_household(retain_until=later)
        cleanup_account_retention(dry_run=False)
        row.refresh_from_db()
        self.assertEqual(row.status, 'withdrawn'); self.assertEqual(row.retain_until, later)
        _, _, short = kept_household(child_email='kept-short@example.test', guardian_email='second-guardian@example.test', retain_until=timezone.now() + timedelta(days=1))
        cleanup_account_retention(dry_run=False)
        short.refresh_from_db()
        self.assertGreater(short.retain_until, timezone.now() + timedelta(days=6))


class FixRound3Tests(TestCase):
    """Review of 8b81e0c, I1: the operator command's queued job must not delete a reader who declared 18+."""
    def operator_job(self, child):
        return OutboxJob.objects.create(kind='privacy_delete', actor=child, dedupe_key=f'privacy:{child.public_id}:operator:{uuid.uuid4()}',
            not_before=timezone.now(), payload={'session_epoch': child.session_epoch, 'operator_request': True})

    def test_probe_pending_operator_job_does_not_delete_an_independent_reader(self):
        from core.jobs import run_due_jobs
        _, child, _ = kept_household()
        job = self.operator_job(child)
        User.objects.filter(pk=child.pk).update(guardian_managed=False)  # as independence does
        run_due_jobs()
        child.refresh_from_db(); job.refresh_from_db()
        self.assertTrue(child.is_active); self.assertEqual(child.email, 'kept-reader@example.test')
        self.assertNotEqual(job.status, 'done')
        self.assertEqual(job.error_code, 'operator_deletion_unavailable')
        self.assertEqual(job.status, 'blocked')

    def test_probe_independence_cancels_pending_operator_deletion(self):
        from core.jobs import run_due_jobs
        _, child, _ = kept_household()
        job = self.operator_job(child)
        response = self.client.post('/api/v1/auth/account-capacity', {'email': child.email, 'password': PASS, **PASSWORD, **ADULT}, content_type='application/json')
        self.assertEqual(response.status_code, 202, response.content)
        job.refresh_from_db(); self.assertEqual(job.status, 'cancelled')
        run_due_jobs()
        child.refresh_from_db(); self.assertTrue(child.is_active)

    def test_operator_job_still_deletes_a_managed_active_account_and_retries_cleanup(self):
        from core.jobs import run_due_jobs
        from .privacy import delete_account
        _, child, _ = kept_household()
        job = self.operator_job(child)
        run_due_jobs()
        job.refresh_from_db(); child.refresh_from_db()
        self.assertEqual(job.status, 'done', job.error_code); self.assertFalse(child.is_active)
        # A retry after anonymisation (storage cleanup) is not refused by the check.
        self.assertEqual(delete_account(job)['status'], 'anonymised')

    def test_member_own_deletion_is_unaffected(self):
        from .privacy import delete_account
        adult = User.objects.create_user('own-delete@example.test', PASS, is_verified=True)
        job = OutboxJob.objects.create(kind='privacy_delete', actor=adult, dedupe_key='own-delete', not_before=timezone.now(), payload={})
        self.assertEqual(delete_account(job)['status'], 'anonymised')

    def test_blocked_job_does_not_keep_a_grant_open_forever(self):
        parent, child, row = kept_household()
        rights = GuardianAuthorization.objects.create(guardian=parent, child=child, **{**DIRECT, 'purpose': 'privacy_delete', 'policy_sha256': '0' * 64,
            'status': 'authorized', 'reviewed_at': timezone.now(), 'evidence_sha256': '1' * 64, 'expires_at': timezone.now() + timedelta(days=1)})
        authority = OutboxJob.objects.create(kind='privacy_delete', actor=child, dedupe_key='blocked-authority', not_before=timezone.now(), status='blocked',
            error_code='guardian_authority_unavailable', payload={'guardian_authorization_id': str(rights.pk), 'guardian_requester_id': parent.pk})
        held = OutboxJob.objects.create(kind='privacy_delete', actor=child, dedupe_key='blocked-hold', not_before=timezone.now(), status='blocked',
            error_code='privacy_hold', payload={'guardian_authorization_id': str(rights.pk), 'guardian_requester_id': parent.pk})
        cleanup_account_retention(dry_run=False)
        rights.refresh_from_db(); self.assertEqual(rights.status, 'authorized')  # before its deadline: left for the job
        GuardianAuthorization.objects.filter(pk=rights.pk).update(expires_at=timezone.now() - timedelta(seconds=1))
        cleanup_account_retention(dry_run=False)
        rights.refresh_from_db(); authority.refresh_from_db(); held.refresh_from_db()
        self.assertEqual(rights.status, 'withdrawn'); self.assertIsNotNone(rights.retain_until)
        self.assertEqual(authority.status, 'cancelled'); self.assertEqual(held.status, 'blocked')
        event = AuditEvent.objects.get(action='guardian.retired', entity_id=str(rights.pk))
        self.assertEqual(event.detail['blocked_jobs'], sorted([str(authority.pk), str(held.pk)]))
        self.assertEqual(event.detail['cancelled_jobs'], [str(authority.pk)])
        self.assertIn('deadline', event.detail['note'])

    def test_pending_job_still_keeps_its_grant_open_after_the_deadline(self):
        parent, child, row = kept_household()
        rights = GuardianAuthorization.objects.create(guardian=parent, child=child, **{**DIRECT, 'purpose': 'privacy_delete', 'policy_sha256': '0' * 64,
            'status': 'authorized', 'reviewed_at': timezone.now(), 'evidence_sha256': '1' * 64, 'expires_at': timezone.now() - timedelta(days=1)})
        OutboxJob.objects.create(kind='privacy_delete', actor=child, dedupe_key='pending-linked', not_before=timezone.now() + timedelta(days=1),
            payload={'guardian_authorization_id': str(rights.pk), 'guardian_requester_id': parent.pk})
        cleanup_account_retention(dry_run=False)
        rights.refresh_from_db(); self.assertEqual(rights.status, 'authorized')
