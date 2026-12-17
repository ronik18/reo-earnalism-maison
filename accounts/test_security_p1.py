"""Regression tests for the P1 security fixes (scan CLAUDE-SECURITY-20261128-203715):
F1 admin sign-in limits, F2 account-wide guess guard without stranger lockout,
uniform login answer (owner decision), F5 return_path checks, F3 contact limits."""
import socket
from types import SimpleNamespace
from unittest.mock import patch
from django.conf import settings
from django.test import Client, TestCase, override_settings
from core.jobs import run_due_jobs
from core.models import OutboxJob
from . import services
from .models import User, EmailActionToken, RateLimitBucket
from .password_consent import PASSWORD_PURPOSE_VERSION, validate_password_purpose_consent

PASS = 'Regression-Password-Choice-47'
CHOICE = {'password_purpose_consent': True, 'password_purpose_version': PASSWORD_PURPOSE_VERSION}


def _no_network(*args, **kwargs):
    raise AssertionError('tests must not reach the network')


# Rate limits count in fixed wall-clock windows (accounts.services: 900 s for the
# account-failure cap, 600 s and others for check_rate). A burst that straddles a
# window edge is split across two counters and never reaches the cap, so these
# tests pin the clock the services read to one instant (400 s into a 900 s window,
# 100 s into a 600 s one, 40 s into a 60 s one, 1300 s into a 3600 s one) instead of
# racing the real clock. Other test modules that count against a window use it too.
FIXED_INSTANT = 1795000500 + 400.25


def freeze_rate_windows(case):
    clock = patch('accounts.services.time', SimpleNamespace(time=lambda: FIXED_INSTANT))
    clock.start()
    case.addCleanup(clock.stop)

ADULT = {'account_capacity': 'adult', 'account_notice_version': 'india-account-v1', 'account_terms_consent': True}

@override_settings(EMAIL_BACKEND='django.core.mail.backends.locmem.EmailBackend', SUPPORT_EMAIL='support@example.test')
@patch('socket.getaddrinfo', _no_network)
@patch.object(socket.socket, 'connect', _no_network)
class SecurityP1Tests(TestCase):
    def setUp(self):
        freeze_rate_windows(self)
        self.user = User.objects.create_user('owner@example.test', PASS, is_verified=True)

    def client_for(self, ip):
        client = Client(enforce_csrf_checks=True, REMOTE_ADDR=ip)
        client.csrf = client.get('/api/v1/session').json()['csrf_token']
        return client

    def login(self, client, email, password):
        response = client.post('/api/v1/auth/login', {'email': email, 'password': password, **CHOICE},
                               content_type='application/json', HTTP_X_CSRFTOKEN=client.csrf)
        if response.status_code == 200:
            client.csrf = response.json()['csrf_token']
        return response

    def guess_from_many_ips(self, email, count):
        for index in range(count):
            response = self.login(self.client_for(f'198.51.100.{index + 1}'), email, 'Wrong-Password-47')
            self.assertEqual(response.status_code, 403)

    # F2: strangers cannot lock the owner out of a browser that signed in before.
    def test_known_browser_keeps_signing_in_while_strangers_are_throttled(self):
        owner = self.client_for('192.0.2.10')
        self.assertEqual(self.login(owner, self.user.email, PASS).status_code, 200)
        self.assertIn(services.KNOWN_CLIENT_COOKIE, owner.cookies)
        owner.post('/api/v1/auth/logout', content_type='application/json', HTTP_X_CSRFTOKEN=owner.csrf)
        owner.csrf = owner.get('/api/v1/session').json()['csrf_token']
        self.guess_from_many_ips(self.user.email, services.ACCOUNT_FAILURE_LIMIT)
        # Unknown clients are now refused before any password check.
        with patch('accounts.services.authenticate') as checked:
            refused = self.login(self.client_for('203.0.113.9'), self.user.email, PASS)
            self.assertEqual(refused.status_code, 429)
            checked.assert_not_called()
        # The owner's known browser is not locked out.
        self.assertEqual(self.login(owner, self.user.email, PASS).status_code, 200)

    # F2 guess bound: rotating networks cannot exceed the account-wide failure budget.
    def test_rotating_networks_meet_a_fixed_account_wide_cap(self):
        self.guess_from_many_ips(self.user.email, services.ACCOUNT_FAILURE_LIMIT)
        with patch('accounts.services.authenticate') as checked:
            for index in range(20):
                ip = f'2001:db8:{index + 1:x}::1'
                self.assertEqual(self.login(self.client_for(ip), self.user.email, 'Another-Guess-47').status_code, 429)
            checked.assert_not_called()

    def test_successes_do_not_count_and_a_reset_clears_the_counter(self):
        for index in range(services.ACCOUNT_FAILURE_LIMIT + 3):
            self.assertEqual(self.login(self.client_for(f'192.0.2.{index + 20}'), self.user.email, PASS).status_code, 200)
        self.guess_from_many_ips(self.user.email, services.ACCOUNT_FAILURE_LIMIT)
        self.assertEqual(self.login(self.client_for('203.0.113.50'), self.user.email, PASS).status_code, 429)
        action = services._create_action(self.user, 'password_reset')
        services.confirm_password_reset(services._token_value(action), 'Brand-New-Password-58',
                                        password_consent=validate_password_purpose_consent(dict(CHOICE)))
        self.assertFalse(RateLimitBucket.objects.filter(purpose='login_failures').exists())
        self.assertEqual(self.login(self.client_for('203.0.113.51'), self.user.email, 'Brand-New-Password-58').status_code, 200)

    # Owner decision: one answer for wrong password and unverified valid credentials.
    def test_unverified_valid_credentials_get_the_same_answer_as_a_wrong_password(self):
        User.objects.create_user('new@example.test', PASS, is_verified=False)
        unverified = self.login(self.client_for('192.0.2.30'), 'new@example.test', PASS)
        wrong = self.login(self.client_for('192.0.2.31'), self.user.email, 'Wrong-Password-47')
        self.assertEqual((unverified.status_code, unverified.json()['code']), (wrong.status_code, wrong.json()['code']))
        self.assertEqual(unverified.json().get('detail'), wrong.json().get('detail'))
        self.assertEqual(unverified.json()['code'], 'invalid_credentials')

    # F1: the admin console shares the limits and the account-wide guard.
    def admin_post(self, client, email, password):
        client.get('/admin/login/')
        token = client.cookies[settings.CSRF_COOKIE_NAME].value
        return client.post('/admin/login/', {'username': email, 'password': password, 'next': '/admin/', **CHOICE}, HTTP_X_CSRFTOKEN=token)

    def test_admin_login_has_per_ip_and_account_limits(self):
        staff = User.objects.create_superuser('staff@example.test', PASS)
        client = Client(enforce_csrf_checks=True, REMOTE_ADDR='192.0.2.40')
        with patch('django.contrib.auth.forms.authenticate', return_value=None) as checked:
            for _ in range(5):
                self.assertEqual(self.admin_post(client, staff.email, 'Wrong-Password-47').status_code, 200)
            self.assertEqual(checked.call_count, 5)
            response = self.admin_post(client, staff.email, 'Wrong-Password-47')
            self.assertContains(response, 'Please wait before trying again.')
            self.assertEqual(checked.call_count, 5)
        self.assertEqual(RateLimitBucket.objects.get(purpose='login_failures').count, 5)

    def test_admin_login_still_works_within_budget(self):
        staff = User.objects.create_superuser('staff2@example.test', PASS)
        client = Client(enforce_csrf_checks=True, REMOTE_ADDR='192.0.2.41')
        response = self.admin_post(client, staff.email, PASS)
        self.assertEqual(response.status_code, 302, response.content)

    # F5: an invalid return_path gets the same answer whether or not the account exists.
    def test_invalid_return_path_answer_is_independent_of_account_existence(self):
        User.objects.create_user('pending@example.test', PASS, is_verified=False)
        for bad in ('//x', '/api/x', '/\ud800'):
            for call in (lambda e: services.request_password_reset(e, bad), lambda e: services.request_email_verification(e, bad)):
                outcomes = []
                for email in ('pending@example.test', 'nobody@example.test'):
                    try:
                        call(email)
                        outcomes.append('accepted')
                    except services.DomainError as error:
                        outcomes.append(error.code)
                self.assertEqual(outcomes, ['invalid_return_path', 'invalid_return_path'])
            outcomes = []
            for email in (self.user.email, 'fresh@example.test'):
                try:
                    # The parent route is retired (owner instruction, 29 Nov 2026); every account carries the 18+ declaration.
                    services.register_member(email, PASS, return_path=bad, **ADULT)
                    outcomes.append('accepted')
                except services.DomainError as error:
                    outcomes.append(error.code)
            self.assertEqual(outcomes, ['invalid_return_path', 'invalid_return_path'])
            # Owner instruction, 29 Nov 2026: the guardian route refuses before any other check.
            with self.assertRaises(services.DomainError) as refused:
                services.register_member('fresh@example.test', PASS, return_path=bad, _guardian_account=True)
            self.assertEqual(refused.exception.code, 'child_accounts_unavailable')
        self.assertFalse(EmailActionToken.objects.exists())

    # F3: one network gets the contract's 3 per hour, whatever email it sends.
    def contact(self, client, email):
        return client.post('/api/v1/contact', {'email': email, 'locale': 'en', 'category': 'other', 'message': 'A real support question.', 'adult_confirmed': True},
                           content_type='application/json', HTTP_X_CSRFTOKEN=client.csrf)

    def test_contact_form_is_limited_per_ipv4_and_ipv6_network(self):
        for prefix in ('192.0.2.60', '2001:db8:aa:bb::'):
            accepted = []
            for index in range(5):
                ip = prefix if ':' not in prefix else f'{prefix}{index + 1:x}'
                accepted.append(self.contact(self.client_for(ip), f'person{index}@example.test').status_code)
            self.assertEqual(accepted, [202, 202, 202, 429, 429])
        self.assertEqual(self.contact(self.client_for('192.0.2.61'), 'other@example.test').status_code, 202)

    def test_security_email_runs_before_queued_support_mail(self):
        from django.utils import timezone
        early = timezone.now() - timezone.timedelta(minutes=5)
        for index in range(3):
            OutboxJob.objects.create(kind='contact_support', dedupe_key=f'contact:test-{index}', payload={'email': 'a@example.test', 'locale': 'en', 'category': 'other', 'message': 'Queued support message.'}, not_before=early)
        action = services._create_action(self.user, 'password_reset')
        order = []
        with patch('accounts.services.process_outbox_job', side_effect=lambda job, **kw: order.append(job.kind) or {}):
            run_due_jobs(limit=1)
        self.assertEqual(order, ['email_action'])
        self.assertTrue(OutboxJob.objects.filter(kind='email_action', dedupe_key=f'email-action:{action.id}').exists())


@patch('socket.getaddrinfo', _no_network)
@patch.object(socket.socket, 'connect', _no_network)
class SecurityP1ReviewFollowUpTests(TestCase):
    """Follow-ups from the independent review of the P1 fix."""
    def setUp(self):
        freeze_rate_windows(self)
        self.user = User.objects.create_user('second@example.test', PASS, is_verified=True)

    def request(self, cookies=None):
        from django.test import RequestFactory
        item = RequestFactory().post('/api/v1/auth/login', REMOTE_ADDR='198.51.100.200')
        item.COOKIES.update(cookies or {})
        return item

    def fill_cap(self, email):
        for _ in range(services.ACCOUNT_FAILURE_LIMIT):
            services.reserve_password_attempt(self.request(), email)

    def test_account_capacity_route_shares_the_account_cap(self):
        from .enrollment import become_independent_with_password
        self.fill_cap(self.user.email)
        with patch('django.contrib.auth.authenticate') as checked, patch('accounts.enrollment.enabled', return_value=True), \
                patch('accounts.enrollment.adult_declaration', return_value={}):
            with self.assertRaises(services.DomainError) as raised:
                become_independent_with_password(self.request(), self.user.email, PASS)
            self.assertEqual(raised.exception.code, 'rate_limited')
            checked.assert_not_called()
        self.assertFalse(RateLimitBucket.objects.filter(purpose='independent_account').exists())

    def test_known_client_cookie_stops_working_after_a_password_reset(self):
        cookie = {services.KNOWN_CLIENT_COOKIE: services.known_client_value(self.user.email, self.user.session_epoch)}
        self.fill_cap(self.user.email)
        services.reserve_password_attempt(self.request(cookie), self.user.email)  # exempt while the epoch matches
        User.objects.filter(pk=self.user.pk).update(session_epoch=self.user.session_epoch + 1)
        with self.assertRaises(services.DomainError) as raised:
            services.reserve_password_attempt(self.request(cookie), self.user.email)
        self.assertEqual(raised.exception.code, 'rate_limited')

    def test_cookie_for_one_account_does_not_exempt_another(self):
        other = User.objects.create_user('third@example.test', PASS, is_verified=True)
        cookie = {services.KNOWN_CLIENT_COOKIE: services.known_client_value(other.email, other.session_epoch)}
        self.fill_cap(self.user.email)
        with self.assertRaises(services.DomainError):
            services.reserve_password_attempt(self.request(cookie), self.user.email)

    def test_reservation_happens_before_the_password_check(self):
        # The slot is taken atomically before authenticate(), so parallel
        # requests cannot all read a count under the cap and pass together.
        seen = []
        def fake_authenticate(request, **kwargs):
            seen.append(RateLimitBucket.objects.get(purpose='login_failures').count)
            return None
        with patch('accounts.services.authenticate', side_effect=fake_authenticate):
            with self.assertRaises(services.DomainError):
                services.login_member(self.request(), self.user.email, 'Wrong-Password-47')
        self.assertEqual(seen, [1])


@override_settings(EMAIL_BACKEND='django.core.mail.backends.locmem.EmailBackend', STAFF_MFA_REQUIRED=False)
@patch('socket.getaddrinfo', _no_network)
@patch.object(socket.socket, 'connect', _no_network)
class KnownClientAfterPasswordChangeTests(TestCase):
    """PR 84 review I1: the browser that completes a password reset or change
    keeps its known-client exemption under the new epoch; every other browser's
    cookie stays invalid."""
    NEW = 'Brand-New-Password-58'

    def setUp(self):
        freeze_rate_windows(self)
        self.user = User.objects.create_user('locked@example.test', PASS, is_verified=True)

    client_for = SecurityP1Tests.client_for
    login = SecurityP1Tests.login
    guess_from_many_ips = SecurityP1Tests.guess_from_many_ips
    admin_post = SecurityP1Tests.admin_post

    def signed_in_elsewhere(self, ip='192.0.2.90'):
        other = self.client_for(ip)
        self.assertEqual(self.login(other, self.user.email, PASS).status_code, 200)
        other.post('/api/v1/auth/logout', content_type='application/json', HTTP_X_CSRFTOKEN=other.csrf)
        other.csrf = other.get('/api/v1/session').json()['csrf_token']
        return other

    def assert_only_completing_browser_is_known(self, completing, other, password):
        self.guess_from_many_ips(self.user.email, services.ACCOUNT_FAILURE_LIMIT)
        with patch('accounts.services.authenticate') as checked:
            self.assertEqual(self.login(other, self.user.email, password).status_code, 429)
            self.assertEqual(self.login(self.client_for('203.0.113.77'), self.user.email, password).status_code, 429)
            checked.assert_not_called()
        self.assertEqual(self.login(completing, self.user.email, password).status_code, 200)

    def test_browser_completing_a_password_reset_stays_known(self):
        other = self.signed_in_elsewhere()
        self.guess_from_many_ips(self.user.email, services.ACCOUNT_FAILURE_LIMIT)
        completing = self.client_for('192.0.2.91')
        action = services._create_action(self.user, 'password_reset')
        response = completing.post('/api/v1/auth/password-resets/confirm',
                                   {'token': services._token_value(action), 'new_password': self.NEW, **CHOICE},
                                   content_type='application/json', HTTP_X_CSRFTOKEN=completing.csrf)
        self.assertEqual(response.status_code, 204, response.content)
        self.assertIn(services.KNOWN_CLIENT_COOKIE, response.cookies)
        self.assert_only_completing_browser_is_known(completing, other, self.NEW)

    def test_browser_completing_the_reset_page_stays_known(self):
        other = self.signed_in_elsewhere()
        self.guess_from_many_ips(self.user.email, services.ACCOUNT_FAILURE_LIMIT)
        completing = self.client_for('192.0.2.92')
        action = services._create_action(self.user, 'password_reset')
        response = completing.post(f'/en/password-reset/{services._token_value(action)}/',
                                   {'password': self.NEW, 'password_purpose_consent': 'on',
                                    'password_purpose_version': CHOICE['password_purpose_version'],
                                    'csrfmiddlewaretoken': completing.csrf})
        self.assertEqual(response.status_code, 200, response.content[:300])
        self.assertIn(services.KNOWN_CLIENT_COOKIE, response.cookies)
        self.assert_only_completing_browser_is_known(completing, other, self.NEW)

    def test_browser_completing_an_api_password_change_stays_known(self):
        other = self.signed_in_elsewhere()
        completing = self.client_for('192.0.2.92')
        self.assertEqual(self.login(completing, self.user.email, PASS).status_code, 200)
        response = completing.post('/api/v1/me/password', {'current_password': PASS, 'new_password': self.NEW, **CHOICE},
                                   content_type='application/json', HTTP_X_CSRFTOKEN=completing.csrf)
        self.assertEqual(response.status_code, 204, response.content)
        self.assertIn(services.KNOWN_CLIENT_COOKIE, response.cookies)
        completing.post('/api/v1/auth/logout', content_type='application/json', HTTP_X_CSRFTOKEN=completing.csrf)
        completing.csrf = completing.get('/api/v1/session').json()['csrf_token']
        self.assert_only_completing_browser_is_known(completing, other, self.NEW)

    def test_browser_completing_an_admin_password_change_stays_known(self):
        User.objects.filter(pk=self.user.pk).update(is_staff=True, is_superuser=True)
        other = Client(enforce_csrf_checks=True, REMOTE_ADDR='192.0.2.93')
        self.assertEqual(self.admin_post(other, self.user.email, PASS).status_code, 302)
        other.post('/admin/logout/', HTTP_X_CSRFTOKEN=other.cookies[settings.CSRF_COOKIE_NAME].value)
        completing = Client(enforce_csrf_checks=True, REMOTE_ADDR='192.0.2.94')
        self.assertEqual(self.admin_post(completing, self.user.email, PASS).status_code, 302)
        completing.get('/admin/password_change/')
        token = completing.cookies[settings.CSRF_COOKIE_NAME].value
        response = completing.post('/admin/password_change/', {'old_password': PASS, 'new_password1': self.NEW,
                                   'new_password2': self.NEW, **CHOICE}, HTTP_X_CSRFTOKEN=token)
        self.assertEqual(response.status_code, 302, response.content)
        self.assertIn(services.KNOWN_CLIENT_COOKIE, response.cookies)
        completing.post('/admin/logout/', HTTP_X_CSRFTOKEN=completing.cookies[settings.CSRF_COOKIE_NAME].value)
        self.guess_from_many_ips(self.user.email, services.ACCOUNT_FAILURE_LIMIT)
        self.assertContains(self.admin_post(other, self.user.email, self.NEW), 'Please wait before trying again.')
        self.assertEqual(self.admin_post(completing, self.user.email, self.NEW).status_code, 302)
