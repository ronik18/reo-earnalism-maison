import json
import uuid
from unittest.mock import patch
from django.conf import settings
from django.db import OperationalError, connection
from django.test import Client, SimpleTestCase, TestCase, override_settings


class StreamCSPTests(SimpleTestCase):
    @override_settings(FEATURES={'video':True}, STREAM_CUSTOMER_HOST='customer-fixture.cloudflarestream.com', RAZORPAY_ENABLED=False)
    def test_qualified_video_allows_only_exact_sdk_and_customer_origin(self):
        from operations.middleware import content_security_policy
        policy=content_security_policy()
        self.assertIn('https://embed.cloudflarestream.com',policy)
        self.assertIn('frame-src https://customer-fixture.cloudflarestream.com',policy)
        self.assertNotIn('unsafe-eval',policy)
        self.assertNotIn('*.cloudflarestream.com',policy)
        with override_settings(FEATURES={'video':False}):
            self.assertNotIn('embed.cloudflarestream.com',content_security_policy())
        with override_settings(STREAM_CUSTOMER_HOST='customer-fixture.cloudflarestream.com; script-src *'):
            self.assertNotIn('embed.cloudflarestream.com',content_security_policy())

@override_settings(FEATURES={'video':False}, RAZORPAY_ENABLED=False, PADDLE_ENABLED=False)
class LearnFilmCSPTests(SimpleTestCase):
    """The Learn page's film plays from YouTube (owner, 24 December 2026): one frame host, and only when a video is set."""
    FILM={'youtube_video_id':'abcDEF12_-3'}

    def directives(self):
        from operations.middleware import content_security_policy
        return dict(part.split(' ',1) for part in content_security_policy().split('; '))

    @override_settings(LEARN_FILM=None)
    def test_without_a_video_every_frame_stays_blocked(self):
        directives=self.directives()
        self.assertEqual(directives['frame-src'],"'none'")
        self.assertNotIn('youtube',' '.join(directives.values()))

    def test_a_video_allows_only_the_no_cookie_player_and_only_as_a_frame(self):
        with override_settings(LEARN_FILM=None):before=self.directives()
        with override_settings(LEARN_FILM=self.FILM):after=self.directives()
        self.assertEqual(after.pop('frame-src'),'https://www.youtube-nocookie.com')
        before.pop('frame-src')
        self.assertEqual(after,before)

    @override_settings(LEARN_FILM=FILM, RAZORPAY_ENABLED=True)
    def test_the_player_joins_the_payment_frames(self):
        self.assertEqual(self.directives()['frame-src'],
                         'https://api.razorpay.com https://checkout.razorpay.com https://www.youtube-nocookie.com')


class RuntimeBoundaryTests(TestCase):
    def test_real_postgresql_and_no_paid_features(self):
        self.assertEqual(connection.vendor, 'postgresql')
        self.assertIn(connection.pg_version // 10000, [17, 18])
        self.assertTrue(all(isinstance(v, bool) for v in settings.FEATURES.values()))
        self.assertFalse(any(settings.FEATURES[k] for k in ['audio','video','offline_text_audio','recurring_billing','google_oauth','phone_otp']))

    def test_liveness_request_id_security_headers_and_private_default(self):
        request_id = str(uuid.uuid4())
        result = self.client.get('/api/v1/health/live', HTTP_X_REQUEST_ID=request_id)
        self.assertEqual(result.status_code,200)
        self.assertEqual(result['X-Request-ID'],request_id)
        self.assertEqual(result.json()['request_id'],request_id)
        self.assertEqual(result['Cache-Control'],'private, no-store')
        self.assertIn("frame-ancestors 'none'",result['Content-Security-Policy'])
        self.assertEqual(result['Referrer-Policy'],'strict-origin-when-cross-origin')

    def test_invalid_trace_id_is_replaced(self):
        result = self.client.get('/api/v1/health/live',HTTP_X_REQUEST_ID='untrusted-arbitrary-value')
        self.assertEqual(uuid.UUID(result['X-Request-ID']).version,4)

    def test_readiness_requires_secret_and_current_migrations(self):
        self.assertEqual(self.client.get('/api/v1/health/ready').status_code,403)
        result=self.client.get('/api/v1/health/ready',HTTP_X_HEALTH_PROBE=settings.HEALTH_PROBE_SECRET)
        self.assertEqual(result.status_code,200,result.content)
        with patch('operations.views.MigrationExecutor') as executor:
            executor.return_value.migration_plan.return_value=['pending']
            result=self.client.get('/api/v1/health/ready',HTTP_X_HEALTH_PROBE=settings.HEALTH_PROBE_SECRET)
            self.assertEqual(result.status_code,503)
            self.assertEqual(result.json()['code'],'schema_not_ready')

    def test_ready_dependency_failure_fails_closed(self):
        with patch('operations.views.MigrationExecutor',side_effect=OperationalError('unavailable')):
            result=self.client.get('/api/v1/health/ready',HTTP_X_HEALTH_PROBE=settings.HEALTH_PROBE_SECRET)
            self.assertEqual(result.status_code,503)
            self.assertTrue(result.json()['retryable'])

    @override_settings(LOCAL=False,ORIGIN_SHARED_SECRET='local-test-origin-key')
    def test_origin_boundary_and_health_exception(self):
        self.assertEqual(self.client.get('/api/v1/session').status_code,403)
        self.assertEqual(self.client.get('/api/v1/session',HTTP_X_MAISON_ORIGIN='local-test-origin-key').status_code,200)
        self.assertEqual(self.client.get('/api/v1/health/live').status_code,200)

    def test_csrf_is_enforced_on_authentication_mutation(self):
        result=Client(enforce_csrf_checks=True).post('/api/v1/auth/login',data=json.dumps({'email':'nobody@example.test','password':'unused'}),content_type='application/json')
        self.assertEqual(result.status_code,403)
        self.assertEqual(result['Content-Type'],'application/problem+json')
        self.assertEqual(result.json()['code'],'csrf_failed')
