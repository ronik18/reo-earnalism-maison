"""GET /api/v1/health/security (Task E2): probe secret, private, no personal data, the app's real flags."""
import json
import re
from datetime import timedelta
from unittest.mock import patch

from django.conf import settings
from django.test import RequestFactory, TestCase, override_settings
from django.utils import timezone

from accounts.models import RateLimitBucket, User
from core.models import OutboxJob
from operations.security_summary import COUNTED_POLICIES, build_summary, razorpay_key_class

URL = '/api/v1/health/security'
UUID = re.compile(r'[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}')


class SecuritySummaryTests(TestCase):
    def get(self, secret=None):
        secret = settings.HEALTH_PROBE_SECRET if secret is None else secret
        return self.client.get(URL, HTTP_X_HEALTH_PROBE=secret)

    def test_summary_requires_probe_secret(self):
        for headers in ({}, {'HTTP_X_HEALTH_PROBE': 'wrong'}, {'HTTP_X_HEALTH_PROBE': ''},
                        {'HTTP_X_HEALTH_PROBE': settings.HEALTH_PROBE_SECRET + 'x'},
                        {'HTTP_X_HEALTH_PROBE': 'ünïcode'}):
            response = self.client.get(URL, **headers)
            self.assertEqual(response.status_code, 403, headers)
            self.assertEqual(response.json()['code'], 'probe_forbidden')
            self.assertNotIn('schema_version', response.json())
        with override_settings(HEALTH_PROBE_SECRET=''):
            self.assertEqual(self.client.get(URL, HTTP_X_HEALTH_PROBE='').status_code, 403)
        with patch('operations.views.hmac.compare_digest', return_value=False) as compare:
            self.assertEqual(self.get().status_code, 403)
        compare.assert_called_once()  # constant-time comparison, not ==
        response = self.get()
        self.assertEqual(response.status_code, 200, response.content)
        self.assertIn('private', response['Cache-Control'])
        self.assertIn('no-store', response['Cache-Control'])
        self.assertEqual(self.client.post(URL, HTTP_X_HEALTH_PROBE=settings.HEALTH_PROBE_SECRET).status_code, 405)

    def test_summary_has_no_personal_data(self):
        staff = User.objects.create_superuser('owner.private@example.test', 'Correct-horse-battery-1')
        User.objects.create_user('reader.private@example.test', 'Correct-horse-battery-1')
        OutboxJob.objects.create(kind='security_alert', dedupe_key='alert:1', actor=staff,
                                 payload={'email': 'owner.private@example.test'}, not_before=timezone.now())
        key = 'rzp_test_' + 'A1b2C3d4E5f6G7'
        with override_settings(RAZORPAY_KEY_ID=key, RAZORPAY_KEY_SECRET='fixture-secret-value',
                               PUBLIC_BASE_URL='https://theearnalism.com'):
            text = self.get().content.decode()
        self.assertNotIn('@', text)
        self.assertIsNone(UUID.search(text), 'no user, device or job id')
        for value in (str(staff.public_id), key, 'A1b2C3d4E5f6G7', 'fixture-secret-value',
                      settings.HEALTH_PROBE_SECRET, settings.SECRET_KEY, 'http://', 'https://',
                      'theearnalism.com', settings.DATABASES['default']['NAME']):
            self.assertNotIn(value, text)
        data = json.loads(text)
        self.assertEqual(data['staff'], {'active': 1, 'without_confirmed_mfa': 1})
        self.assertEqual(data['last_24h']['security_alerts_pending'], 1)
        self.assertEqual(data['razorpay']['key_prefix_class'], 'test')

    def test_summary_reports_flags(self):
        features = {**settings.FEATURES, 'audio': True, 'video': False, 'offline_text_audio': False, 'video_download': False}
        with override_settings(FEATURES=features, FREE_ACCESS_ENABLED=True, RAZORPAY_ENABLED=False, RAZORPAY_MODE='test',
                               RAZORPAY_KEY_ID='', PADDLE_ENABLED=False, PADDLE_ENV='sandbox',
                               SECURITY_EVENT_LOGGING=True, STAFF_MFA_REQUIRED=True), \
                patch.dict('os.environ', {'RENDER_GIT_COMMIT': 'a' * 40}):
            data = self.get().json()
        self.assertEqual(data['schema_version'], 1)
        self.assertEqual(data['commit'], 'a' * 40)
        self.assertEqual(data['environment'], settings.ENVIRONMENT)
        self.assertIs(data['debug'], settings.DEBUG)
        self.assertEqual(data['features'], {'audio': True, 'video': False, 'offline_text_audio': False,
                                            'video_download': False})
        self.assertIs(data['free_access'], True)
        self.assertEqual(data['razorpay'], {'enabled': False, 'mode': 'test', 'key_prefix_class': 'unset'})
        # Carried rule: Paddle's environment is reported even while Paddle is off (pay.paddle reads both).
        self.assertEqual(data['paddle'], {'enabled': False, 'environment': 'sandbox'})
        self.assertIs(data['security_event_logging'], True)
        self.assertIs(data['staff_mfa_required'], True)
        self.assertEqual(data['media_storage'], settings.MEDIA_STORAGE_BACKEND)
        self.assertIs(data['content_ledger'], False)
        self.assertEqual(data['pending_migrations'], 0)
        # The local test role owns the database (A5): reported as it is, never as a constant.
        self.assertIs(data['runtime_role_is_owner'], True)
        self.assertIn('has_temp', data['runtime_role'])
        self.assertIsInstance(data['runtime_role']['has_temp'], bool)
        # Offline is off: nothing is stored on devices, and no encryption is claimed before Task A6.
        self.assertEqual(data['offline_storage'], 'none')
        self.assertEqual(data['offline_licence_max_days'], 1)
        last = data['last_24h']
        self.assertEqual(set(last['rate_limited']), set(COUNTED_POLICIES))
        self.assertEqual((last['content_holds_new'], last['content_holds_active']), (0, 0))
        self.assertIsNone(last['webhook_signature_failures'])
        self.assertEqual(last['csp_reports'], {})
        with override_settings(PADDLE_ENABLED=True, PADDLE_ENV='live', RAZORPAY_ENABLED=True, RAZORPAY_MODE='live',
                               RAZORPAY_KEY_ID='rzp_live_X'), patch.dict('os.environ', {'RENDER_GIT_COMMIT': 'nope'}):
            data = build_summary()
        self.assertEqual(data['paddle'], {'enabled': True, 'environment': 'live'})
        self.assertEqual(data['razorpay'], {'enabled': True, 'mode': 'live', 'key_prefix_class': 'live'})
        self.assertIsNone(data['commit'])

    def test_offline_storage_reports_the_current_truth(self):
        with override_settings(FEATURES={**settings.FEATURES, 'offline_text_audio': True}):
            data = build_summary()
        self.assertEqual(data['offline_storage'], 'plain')  # until Task A6 ships encrypted storage
        self.assertNotEqual(data['offline_storage'], 'encrypted_account_bound')
        source = (settings.BASE_DIR / 'reader/download_services.py').read_text()
        # The reported cap follows the code; when A6 changes the licence cap, this summary must change with it.
        self.assertIn('now+timedelta(hours=24)', source)
        self.assertEqual(data['offline_licence_max_days'], 1)

    def test_unknown_runtime_role_and_migrations_are_null(self):
        with patch('operations.security_summary.runtime_role_report', side_effect=RuntimeError('catalog')), \
                patch('operations.security_summary.MigrationExecutor', side_effect=RuntimeError('db')):
            data = self.get().json()
        self.assertIsNone(data['runtime_role_is_owner'])
        self.assertIsNone(data['runtime_role'])
        self.assertIsNone(data['pending_migrations'])
        with patch('operations.security_summary.runtime_role_report',
                   return_value={'role': 'maison_app', 'is_owner': False,
                                 **{f: False for f in ('superuser', 'create_role', 'create_database', 'neon_superuser_member',
                                                       'privileged_role_member', 'database_owner', 'database_create',
                                                       'schema_create', 'owns_schema', 'owns_public_objects', 'has_temp')}}):
            data = self.get().json()
        self.assertIs(data['runtime_role_is_owner'], False)
        self.assertNotIn('maison_app', json.dumps(data))

    def test_rate_limited_counts_over_limit_windows_in_the_last_day(self):
        now = timezone.now()
        window = int(now.timestamp()) // 60
        RateLimitBucket.objects.create(key_hash='a' * 64, purpose='api_public_read', window=window, count=121,
                                       expires_at=now + timedelta(minutes=2))
        RateLimitBucket.objects.create(key_hash='b' * 64, purpose='api_public_read', window=window, count=120,
                                       expires_at=now + timedelta(minutes=2))
        RateLimitBucket.objects.create(key_hash='c' * 64, purpose='api_public_read', window=window - 2000, count=500,
                                       expires_at=now + timedelta(minutes=2))
        RateLimitBucket.objects.create(key_hash='d' * 64, purpose='public_authentication_identity',
                                       window=int(now.timestamp()) // 900, count=6, expires_at=now + timedelta(hours=1))
        last = build_summary(now=now)['last_24h']
        self.assertEqual(last['rate_limited']['public_read'], 1)
        self.assertEqual(last['rate_limited']['authentication'], 1)
        self.assertEqual(last['rate_limited']['member_read'], 0)
        self.assertEqual(last['rate_limited_basis'], 'retained_windows')

    def test_razorpay_key_class_never_returns_the_key(self):
        self.assertEqual([razorpay_key_class(v) for v in ('', 'rzp_test_abc', 'rzp_live_abc', 'abc')],
                         ['unset', 'test', 'live', 'other'])

    def test_summary_route_is_exempt_from_the_territory_gate_like_readiness(self):
        from django.http import HttpResponse
        from operations.middleware import OriginMiddleware
        with override_settings(LOCAL=False, ORIGIN_SHARED_SECRET='o' * 32, INDIA_FIRST_LAUNCH_ENABLED=True,
                               MAISON_SERVICE_TERRITORIES=['IN']):
            request = RequestFactory().get(URL, HTTP_X_MAISON_ORIGIN='o' * 32, HTTP_X_MAISON_COUNTRY='US')
            request.request_id = 'r'
            request.territory, request.trusted_client_ip = 'ZZ', None
            self.assertEqual(OriginMiddleware(lambda r: HttpResponse('ok'))(request).status_code, 200)
            forged = RequestFactory().get(URL, HTTP_X_MAISON_ORIGIN='forged', HTTP_X_MAISON_COUNTRY='IN')
            forged.request_id = 'r'
            forged.territory, forged.trusted_client_ip = 'ZZ', None
            self.assertEqual(OriginMiddleware(lambda r: HttpResponse('ok'))(forged).status_code, 403)

    def test_openapi_documents_the_route(self):
        contract = json.loads((settings.BASE_DIR / 'contracts/openapi.yaml').read_text())
        operation = contract['paths']['/health/security']['get']
        self.assertEqual(operation['security'], [{'healthProbe': []}])
        self.assertEqual(operation['x-cache-policy'], 'private_no_store')
        self.assertEqual(operation['x-rate-limit'], {'policy': 'health'})
        schema = contract['components']['schemas']['SecuritySummary']
        data = self.get().json()
        self.assertEqual(set(data), set(schema['properties']))
        self.assertEqual(set(schema['required']), set(data))
        self.assertEqual(set(data['last_24h']), set(schema['properties']['last_24h']['properties']))
        self.assertEqual(set(data['runtime_role']), set(schema['properties']['runtime_role']['properties']))
