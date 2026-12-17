"""Latency work: single-statement rate limiter and lock-free read paths (query counts are asserted)."""
import threading
from django.db import connection,connections
from django.test import Client,TestCase,TransactionTestCase
from django.test.utils import CaptureQueriesContext
from core.api import DomainError
from .models import User,RateLimitBucket,Preferences,Consent
from . import services
from .test_security_p1 import freeze_rate_windows


class RateLimiterStatementTests(TestCase):
    # Each test here counts calls in one window (and reads its single row), so the limiter's clock is held still.
    def setUp(self):freeze_rate_windows(self)
    def test_check_rate_is_one_query_and_keeps_semantics(self):
        services.check_rate('q-test','x',2,60)  # warm: first call creates the row
        with self.assertNumQueries(1):
            meta=services.check_rate('q-test','x',2,60)
        self.assertEqual(meta['remaining'],0)
        with self.assertRaises(DomainError) as caught:services.check_rate('q-test','x',2,60)
        self.assertEqual(caught.exception.status if hasattr(caught.exception,'status') else 429,429)
        self.assertEqual(caught.exception.rate_limit['remaining'],0)
        self.assertEqual(RateLimitBucket.objects.get().count,3)
    def test_first_call_is_one_query_and_expiry_set_only_on_create(self):
        with self.assertNumQueries(1):services.check_rate('q-test2','y',5,60)
        first=RateLimitBucket.objects.get().expires_at
        services.check_rate('q-test2','y',5,60)
        self.assertEqual(RateLimitBucket.objects.get().expires_at,first)
    def test_expiry_index_exists(self):
        with connection.cursor() as c:
            c.execute("select indexname from pg_indexes where tablename='maison_rate_limit_bucket'")
            self.assertIn('maison_rate_bucket_expiry_idx',{r[0] for r in c.fetchall()})


class RateLimiterConcurrencyTests(TransactionTestCase):
    def test_concurrent_callers_never_lose_an_increment(self):
        freeze_rate_windows(self)  # all 40 increments must land in one window's row
        threads_n,each=8,5;errors=[]
        def work():
            try:
                for _ in range(each):
                    try:services.check_rate('q-conc','same',10**6,3600)
                    except DomainError:pass
            except Exception as e:errors.append(e)
            finally:connections.close_all()
        ts=[threading.Thread(target=work) for _ in range(threads_n)]
        [t.start() for t in ts];[t.join() for t in ts]
        self.assertEqual(errors,[])
        self.assertEqual(RateLimitBucket.objects.get().count,threads_n*each)


# Whole-request query counts on a warm member GET (auth/device/limiter included).
EXPECTED={'/api/v1/session':7,'/api/v1/me/profile':7,'/api/v1/me/preferences':7,'/api/v1/me/consents':7}


class ReadPathTests(TestCase):
    def setUp(self):
        self.user=User.objects.create_user('perf@example.test','A-strong-test-password47',is_verified=True)
        Preferences.objects.get_or_create(user=self.user);Consent.objects.get_or_create(user=self.user)
        self.client=Client();r=self.client.post('/api/v1/auth/login',{'email':'perf@example.test','password':'A-strong-test-password47','password_purpose_consent':True,'password_purpose_version':'password-account-v1'},content_type='application/json');self.assertEqual(r.status_code,200,r.content)
    def statements(self,path):
        self.client.get(path)  # warm (device/session creation)
        with CaptureQueriesContext(connection) as ctx:response=self.client.get(path)
        self.assertEqual(response.status_code,200,path)
        sql=[q['sql'] for q in ctx.captured_queries]
        return sql
    def test_get_read_paths_take_no_row_lock_or_transaction(self):
        for path in ['/api/v1/session','/api/v1/me/profile','/api/v1/me/preferences','/api/v1/me/consents']:
            sql=self.statements(path)
            self.assertFalse([s for s in sql if 'FOR UPDATE' in s],path)
            self.assertFalse([s for s in sql if s.startswith(('SAVEPOINT','RELEASE'))],path)
            self.assertEqual(len(sql),EXPECTED[path],path)
    def test_session_and_profile_bodies_unchanged(self):
        body=self.client.get('/api/v1/me/profile').json()
        self.assertEqual(body['email'],'perf@example.test');self.assertEqual(body['version'],self.user.version)
        self.assertTrue(self.client.get('/api/v1/session').json()['authenticated'])
    def test_inactive_member_is_still_refused_on_reads(self):
        User.objects.filter(pk=self.user.pk).update(is_active=False)
        self.assertIn(self.client.get('/api/v1/me/profile').status_code,(401,403))
    def test_writes_keep_the_row_lock(self):
        with CaptureQueriesContext(connection) as ctx:
            r=self.client.patch('/api/v1/me/profile',data='{"display_name":"Zed"}',content_type='application/json',headers={'If-Match':'"v%d"'%self.user.version})
        self.assertTrue([q for q in ctx.captured_queries if 'FOR UPDATE' in q['sql']],r.status_code)
