"""Contract public_read and search policies (openapi x-rate-policies) on API and SSR routes."""
import json
import uuid
from unittest.mock import patch
from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.models import AnonymousUser
from django.http import JsonResponse
from django.test import TestCase,RequestFactory,override_settings
from accounts.models import RateLimitBucket
from core.rate_limits import MemberRateLimitMiddleware,_operations,_policy,_policy_path


@override_settings(LOCAL=True,PUBLIC_BASE_URL='https://maison.example',ALLOWED_HOSTS=['maison.example','testserver'],MAISON_PUBLICATION_TERRITORIES=['IN'])
class PublicRateLimitTests(TestCase):
    def setUp(self):
        # One fixed instant inside a window, so a burst never straddles a minute boundary.
        clock=patch('accounts.services.time.time',return_value=1795000010.25);clock.start();self.addCleanup(clock.stop)

    def get(self,path,ip='192.0.2.10',**extra):
        return self.client.get(path,REMOTE_ADDR=ip,**extra)

    def sign_in(self,email):
        user=get_user_model().objects.create_user(email,'A-strong-local-password-47',is_verified=True)
        self.client.get('/en/sign-in/')
        data={'email':email,'password':'A-strong-local-password-47','return_to':'/en/vault/','password_purpose_consent':'on','password_purpose_version':'password-account-v1'}
        if settings.CSRF_COOKIE_NAME in self.client.cookies:data['csrfmiddlewaretoken']=self.client.cookies[settings.CSRF_COOKIE_NAME].value
        self.assertEqual(self.client.post('/en/sign-in/',data).status_code,302)
        self.assertEqual(self.client.get('/en/vault/').status_code,200)
        return user

    def exhaust(self,paths,limit,ip='192.0.2.10'):
        for n in range(limit):
            response=self.get(paths[n%len(paths)],ip)
            self.assertNotEqual(response.status_code,429,(n,paths[n%len(paths)]))
            self.assertNotEqual(response.status_code,503,(n,paths[n%len(paths)]))

    def assertLimited(self,response,limit):
        self.assertEqual(response.status_code,429,response.content[:200])
        self.assertEqual(response['RateLimit-Limit'],str(limit))
        self.assertEqual(response['RateLimit-Remaining'],'0')
        self.assertEqual(response['RateLimit-Reset'],'10')
        self.assertEqual(response['Retry-After'],response['RateLimit-Reset'])
        self.assertIn('no-store',response['Cache-Control'])

    def test_policies_come_from_the_contract(self):
        rules={(expression.pattern,method):(name,policy) for expression,method,name,policy in _operations()}
        self.assertEqual(rules[('^/api/v1/content/previews/[^/]+$','GET')],('public_read',{'requests':120,'window_seconds':60,'scope':'IP'}))
        self.assertEqual(rules[('^/api/v1/search$','GET')][0],'search')
        self.assertEqual(rules[('^/api/v1/search$','GET')][1]['requests'],30)
        self.assertEqual(rules[('^/api/v1/home$','GET')][0],'public_read')

    def test_preview_api_limited_per_ip(self):
        path='/api/v1/content/previews/'+str(uuid.uuid4())
        self.exhaust([path],120)
        self.assertLimited(self.get(path),120)
        self.assertEqual(json.loads(self.get(path).content)['code'],'rate_limited')
        # Another client network is unaffected.
        self.assertNotEqual(self.get(path,ip='192.0.2.11').status_code,429)

    def test_audio_preview_limited_per_ip(self):
        api='/api/v1/content/audio-previews/'+str(uuid.uuid4())
        page='/en/listen/'+str(uuid.uuid4())+'/preview/'
        # The SSR preview page and the API share one public_read budget.
        self.exhaust([api,page],120)
        self.assertLimited(self.get(api),120)
        denied=self.get(page)
        self.assertLimited(denied,120)
        self.assertTrue(denied['Content-Type'].startswith('text/html'))
        self.assertNotEqual(self.get(api,ip='192.0.2.11').status_code,429)

    def test_play_preview_shares_the_audio_preview_bucket(self):
        factory=RequestFactory();edition=str(uuid.uuid4())
        def resolve(path):
            request=factory.get(path);request.user=AnonymousUser()
            return _policy(request),_policy_path(request)
        play,play_path=resolve('/en/play/'+edition+'/preview/')
        listen,listen_path=resolve('/en/listen/'+edition+'/preview/')
        self.assertEqual(play_path,'/api/v1/content/audio-previews/page')
        self.assertEqual(play_path,listen_path)
        self.assertEqual(play[0],'public_read');self.assertEqual(play,listen)
        self.assertEqual(resolve('/en/play/'+edition+'/')[0],(None,None))
        # Same budget in practice: play and listen previews draw from one counter.
        self.exhaust(['/en/play/'+edition+'/preview/','/en/listen/'+edition+'/preview/'],120)
        self.assertLimited(self.get('/en/play/'+edition+'/preview/'),120)

    def test_search_limited_per_ip_and_member(self):
        paths=['/api/v1/search?q=a','/api/v1/catalog?q=b','/en/search/?q=c','/en/explore/']
        self.exhaust(paths,30)
        for path in paths:self.assertLimited(self.get(path),30)
        self.assertTrue(self.get('/en/search/?q=d')['Content-Type'].startswith('text/html'))
        self.assertNotEqual(self.get('/api/v1/search?q=a',ip='192.0.2.11').status_code,429)
        # A signed-in member is keyed by member and IP, so a busy shared address
        # does not consume the member's budget, and the member is still bounded.
        self.sign_in('search-limit@example.test')
        self.exhaust(paths,30)
        self.assertLimited(self.get('/api/v1/search?q=a'),30)
        self.assertEqual(RateLimitBucket.objects.filter(purpose='api_search').count(),3)

    def test_anonymous_reader_page_limited(self):
        edition=str(uuid.uuid4());unit=str(uuid.uuid4())
        paths=['/en/read/'+edition+'/'+unit+'/','/en/read/'+edition+'/','/api/v1/content/previews/'+str(uuid.uuid4())]
        self.exhaust(paths,120)
        denied=self.get(paths[0])
        self.assertLimited(denied,120)
        self.assertTrue(denied['Content-Type'].startswith('text/html'))
        self.assertNotIn(b'"code"',denied.content)
        # Signed-in reader pages are not on the anonymous public_read budget.
        RateLimitBucket.objects.all().delete()
        self.sign_in('reader-limit@example.test')
        self.get(paths[0])
        self.assertFalse(RateLimitBucket.objects.filter(purpose='api_public_read').exists())

    def test_catalog_cache_headers_unchanged_under_limit(self):
        for path,limit in [('/api/v1/home?locale=en&territory=IN',120),('/api/v1/catalog?locale=en&territory=IN',30)]:
            response=self.client.get(path,HTTP_HOST='maison.example',secure=True,REMOTE_ADDR='192.0.2.20')
            self.assertEqual(response.status_code,200,response.content[:200])
            self.assertEqual(response['Cache-Control'],'public, max-age=0, must-revalidate')
            self.assertTrue(response['Cloudflare-CDN-Cache-Control'].startswith('public, max-age='))
            # Per-client counters never ride on a shared-cacheable response.
            for header in ('RateLimit-Limit','RateLimit-Remaining','RateLimit-Reset','Retry-After'):self.assertNotIn(header,response)
        self.assertEqual(RateLimitBucket.objects.filter(purpose__in=['api_public_read','api_search']).count(),2)

    def test_non_get_and_unlisted_pages_have_no_public_policy(self):
        factory=RequestFactory()
        for method,path in [('post','/en/search/'),('get','/en/titles/x/'),('get','/en/read/'),('get','/api/v1/catalog/extra')]:
            request=getattr(factory,method)(path);request.user=AnonymousUser()
            self.assertEqual(_policy(request),(None,None),(method,path))


class PublicClientContextTests(TestCase):
    def setUp(self):
        self.factory=RequestFactory();self.called=0
        def downstream(request):self.called+=1;return JsonResponse({'ok':True})
        self.middleware=MemberRateLimitMiddleware(downstream)

    @override_settings(LOCAL=False)
    def test_missing_trusted_ip_is_unavailable_not_unlimited(self):
        for path,html in [('/api/v1/content/previews/'+str(uuid.uuid4()),False),('/api/v1/search',False),('/en/search/',True),('/en/read/'+str(uuid.uuid4())+'/',True)]:
            request=self.factory.get(path,REMOTE_ADDR='127.0.0.1',HTTP_CF_CONNECTING_IP='203.0.113.1')
            request.user=AnonymousUser();request.session={};request.trusted_client_ip=None;request.request_id=str(uuid.uuid4())
            response=self.middleware(request)
            self.assertEqual(response.status_code,503,path)
            self.assertIn('Retry-After',response)
            if html:self.assertTrue(response['Content-Type'].startswith('text/html'),path)
            else:self.assertEqual(json.loads(response.content)['code'],'client_context_unavailable')
        self.assertEqual(self.called,0)
        self.assertFalse(RateLimitBucket.objects.exists())

    @override_settings(LOCAL=False)
    def test_trusted_ip_is_the_identity(self):
        request=self.factory.get('/api/v1/search',REMOTE_ADDR='127.0.0.1')
        request.user=AnonymousUser();request.session={};request.trusted_client_ip='2001:db8::5'
        self.assertEqual(self.middleware(request)['RateLimit-Limit'],'30')
        self.assertEqual(self.called,1)


class ClientNetworkIdentityTests(TestCase):
    """Fix round 1: one IPv6 /64 is one client for every policy; IPv4 is unchanged."""
    def setUp(self):
        self.factory=RequestFactory()
        self.middleware=MemberRateLimitMiddleware(lambda request:JsonResponse({'ok':True}))
        clock=patch('accounts.services.time.time',return_value=1795000010.25);clock.start();self.addCleanup(clock.stop)

    def search(self,trusted):
        request=self.factory.get('/api/v1/search',REMOTE_ADDR='127.0.0.1')
        request.user=AnonymousUser();request.session={};request.trusted_client_ip=trusted;request.request_id=str(uuid.uuid4())
        return self.middleware(request)

    def test_identity_normalisation(self):
        from ipaddress import ip_address
        from core.rate_limits import client_network
        self.assertEqual(client_network(ip_address('2001:db8:1:2:aaaa::1')),'2001:db8:1:2::/64')
        self.assertEqual(client_network(ip_address('2001:db8:1:2:ffff:ffff:ffff:ffff')),'2001:db8:1:2::/64')
        self.assertEqual(client_network(ip_address('203.0.113.7')),'203.0.113.7')
        self.assertEqual(client_network(ip_address('::ffff:203.0.113.7')),'203.0.113.7')

    @override_settings(LOCAL=False)
    def test_addresses_in_one_64_share_a_bucket(self):
        for n in range(30):self.assertEqual(self.search('2001:db8:5:6::'+format(n+1,'x')).status_code,200)
        self.assertEqual(self.search('2001:db8:5:6:dead:beef:0:1').status_code,429)
        self.assertEqual(RateLimitBucket.objects.filter(purpose='api_search').count(),1)
        # A different /64 is a different client.
        self.assertEqual(self.search('2001:db8:5:7::1').status_code,200)
        self.assertEqual(RateLimitBucket.objects.filter(purpose='api_search').count(),2)

    @override_settings(LOCAL=False)
    def test_ipv4_unchanged_and_mapped_ipv6_is_the_ipv4_client(self):
        for n in range(30):self.assertEqual(self.search('203.0.113.7').status_code,200)
        self.assertEqual(self.search('::ffff:203.0.113.7').status_code,429)
        self.assertEqual(self.search('203.0.113.8').status_code,200)
        self.assertEqual(RateLimitBucket.objects.filter(purpose='api_search').count(),2)

    @override_settings(LOCAL=False)
    def test_malformed_ip_fails_closed(self):
        for trusted in [None,'','not-an-ip','2001:db8::/64','203.0.113.1, 203.0.113.2']:
            response=self.search(trusted)
            self.assertEqual(response.status_code,503,trusted)
            self.assertEqual(json.loads(response.content)['code'],'client_context_unavailable')
        self.assertFalse(RateLimitBucket.objects.exists())


class ExpiredBucketCleanupTests(TestCase):
    def make_expired(self,count,purpose='api_public_read'):
        from datetime import timedelta
        from django.utils import timezone
        past=timezone.now()-timedelta(minutes=5)
        RateLimitBucket.objects.bulk_create([RateLimitBucket(key_hash=format(n,'064x'),purpose=purpose,window=1,count=1,expires_at=past) for n in range(count)])

    def test_cleanup_loops_until_no_expired_bucket_remains(self):
        from django.utils import timezone
        from datetime import timedelta
        from core.rate_limits import cleanup_expired_rate_buckets
        self.make_expired(25)
        live=RateLimitBucket.objects.create(key_hash='f'*64,purpose='api_search',window=2,count=1,expires_at=timezone.now()+timedelta(minutes=1))
        self.assertEqual(cleanup_expired_rate_buckets(batch=10),{'deleted':25,'time_budget_exhausted':False})
        self.assertEqual(list(RateLimitBucket.objects.all()),[live])

    def test_cleanup_stops_at_its_time_budget(self):
        from core.rate_limits import cleanup_expired_rate_buckets
        self.make_expired(25)
        ticks=iter([0,6,12,18])
        self.assertEqual(cleanup_expired_rate_buckets(batch=10,max_seconds=5,clock=lambda:next(ticks)),{'deleted':10,'time_budget_exhausted':True})
        self.assertEqual(RateLimitBucket.objects.count(),15)

    def test_run_maintenance_clears_more_than_one_batch(self):
        import io
        from unittest.mock import patch as mock_patch
        from django.core.management import call_command
        self.make_expired(2500)
        with mock_patch('core.jobs.run_due_jobs',return_value={'processed':0}):
            call_command('run_maintenance',stdout=io.StringIO())
        self.assertFalse(RateLimitBucket.objects.exists())
        from core.models import OutboxJob
        receipt=OutboxJob.objects.get(dedupe_key='scheduled-run:maintenance:v1').payload['latest']
        self.assertEqual(receipt['counts']['rate_counters'],{'deleted':2500,'time_budget_exhausted':False})
